"""Generate grounded draft traces from the live 239-passage collection."""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import ExtractiveGenerator, GroundedAnswerGenerator, evidence_from_hits
from app.retrieval.corpus import CACHE, DATA, digest
from app.retrieval.encoder import Encoder
from app.retrieval.hybrid import BM25, CANDIDATE_LIMIT, CrossEncoder, rerank, rrf
from app.retrieval.index import ALIAS, client, inventory, search


async def timed_dense(http, vector):
    started = time.perf_counter_ns()
    hits = await search(http, vector, name=ALIAS, limit=CANDIDATE_LIMIT)
    return hits, (time.perf_counter_ns() - started) / 1e6


async def timed_bm25(bm25, question):
    started = time.perf_counter_ns()
    hits = await asyncio.to_thread(bm25.search, question, limit=CANDIDATE_LIMIT)
    return hits, (time.perf_counter_ns() - started) / 1e6


async def run(output: Path, use_transformer: bool = False, use_reranker: bool = True):
    cases = json.loads((DATA / "benchmark_candidates.json").read_text(encoding="utf-8"))
    model_generator = None
    if use_transformer:
        from app.generation import LocalTransformersGenerator

        model_generator = LocalTransformersGenerator()
    raw_generator = model_generator or ExtractiveGenerator()
    generator = GroundedAnswerGenerator(raw_generator)
    encoder = Encoder()
    reranker = CrossEncoder() if use_reranker else None
    async with client() as http:
        points = await inventory(http, ALIAS)
        if len(points) != 239:
            raise RuntimeError(f"Expected 239 indexed passages, found {len(points)}")
        bm25 = BM25(
            [{"id": identifier, "payload": payload} for identifier, payload in points.items()]
        )
        traces = []
        for case in cases:
            started = time.perf_counter_ns()
            vector = await asyncio.to_thread(encoder.encode, [case["question"]], "query")
            parallel_started = time.perf_counter_ns()
            dense, lexical = await asyncio.gather(
                timed_dense(http, vector[0]), timed_bm25(bm25, case["question"])
            )
            retrieval_ms = (time.perf_counter_ns() - parallel_started) / 1e6
            fused_started = time.perf_counter_ns()
            fused = rrf(dense[0], lexical[0], limit=CANDIDATE_LIMIT)
            fusion_ms = (time.perf_counter_ns() - fused_started) / 1e6
            reranking_ms = 0.0
            final_hits = fused[:5]
            if reranker:
                reranking_started = time.perf_counter_ns()
                final_hits = await asyncio.to_thread(rerank, case["question"], fused, reranker)
                reranking_ms = (time.perf_counter_ns() - reranking_started) / 1e6
            evidence = evidence_from_hits(final_hits)
            generation_started = time.perf_counter_ns()
            if not case.get("answerable", True):
                first_token_ms = None
                generation_ms = 0.0
                result = generator.validate(case["question"], evidence, "[ABSTAIN] out_of_scope")
            elif hasattr(raw_generator, "generate_with_timings"):
                raw, first_token_ms, generation_ms = raw_generator.generate_with_timings(
                    case["question"], evidence
                )
                result = generator.validate(case["question"], evidence, raw)
            else:
                first_token_ms = None
                result = generator.answer(case["question"], evidence)
                generation_ms = (time.perf_counter_ns() - generation_started) / 1e6
            traces.append(
                {
                    "id": case["id"],
                    "question": case["question"],
                    "expected_codes": case.get("expected_codes", []),
                    "status": result.status,
                    "answer": result.answer,
                    "abstention_reason": result.abstention_reason,
                    "citations": list(result.citations),
                    "contexts": [item.content for item in evidence],
                    "retrieved_codes": [item.code for item in evidence],
                    "timing_ms": {
                        "dense": round(dense[1], 3),
                        "bm25": round(lexical[1], 3),
                        "retrieval_parallel": round(retrieval_ms, 3),
                        "fusion": round(fusion_ms, 3),
                        "reranking": round(reranking_ms, 3),
                        "first_token": round(first_token_ms, 3) if first_token_ms else None,
                        "generation": round(generation_ms, 3),
                        "complete_response": round((time.perf_counter_ns() - started) / 1e6, 3),
                    },
                }
            )
    document = {
        "evidence_status": "candidate_draft_not_human_reviewed",
        "questions_sha256": digest(cases),
        "generator": "local_transformers" if use_transformer else "extractive_grounded",
        "generation_model": raw_generator.model_name if use_transformer else None,
        "reranker": CrossEncoder.model_name if use_reranker else None,
        "collection": ALIAS,
        "points": 239,
        "traces": traces,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"M4_GROUNDED_RESULT={json.dumps({'answered': sum(t['status'] == 'answered' for t in traces), 'abstained': sum(t['status'] == 'abstained' for t in traces), 'output': str(output)}, ensure_ascii=False)}",
        flush=True,
    )
    return document


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CACHE / "m4_grounded_traces.json")
    parser.add_argument(
        "--transformer", action="store_true", help="Use the configured local Transformers model"
    )
    parser.add_argument("--no-rerank", action="store_true", help="Keep the RRF top five")
    arguments = parser.parse_args()
    asyncio.run(run(arguments.output, arguments.transformer, not arguments.no_rerank))
