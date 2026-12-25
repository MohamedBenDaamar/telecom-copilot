"""Generate grounded draft traces from the live 239-passage collection."""

import argparse
import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import (
    ExtractiveGenerator,
    GroundedAnswerGenerator,
    NativeInstruct,
    complete_context,
    relevant,
    evidence_from_hits,
)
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


async def run(
    output: Path,
    use_transformer=False,
    use_reranker=False,
    dataset=DATA / "benchmark_candidates.json",
    native=False,
    native_model=NativeInstruct.qwen_3b,
):
    if output.exists():
        raise FileExistsError(output)
    cases = json.loads(dataset.read_text(encoding="utf-8"))
    queries = [(case["id"], case["question"]) for case in cases]
    document = await predict(queries, use_transformer, use_reranker, native, native_model)
    document["questions_sha256"] = digest(cases)
    traces = document["traces"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(
        f"M4_GROUNDED_RESULT={json.dumps({'answered': sum(t['status'] == 'answered' for t in traces), 'abstained': sum(t['status'] == 'abstained' for t in traces), 'output': str(output)}, ensure_ascii=False)}",
        flush=True,
    )
    return document


async def predict(queries, use_transformer, use_reranker, native, native_model):
    """Inference accepts (id, question) pairs and has no dataset or reference argument."""
    snapshot = json.loads((CACHE / "twilio.json").read_text())["documents"]
    sections = {
        (doc["source"], s["section"]): s["content"] for doc in snapshot for s in doc["sections"]
    }
    model_generator = None
    if use_transformer:
        from app.generation import LocalTransformersGenerator

        model_generator = LocalTransformersGenerator()
    encoder = Encoder()
    raw_generator = (
        NativeInstruct(native_model) if native else model_generator or ExtractiveGenerator()
    )
    generator = GroundedAnswerGenerator(raw_generator)
    reranker = CrossEncoder() if use_reranker else None
    async with client() as http:
        points = await inventory(http, ALIAS)
        if len(points) != 239:
            raise RuntimeError(f"Expected 239 indexed passages, found {len(points)}")
        bm25 = BM25(
            [{"id": identifier, "payload": payload} for identifier, payload in points.items()]
        )
        traces = []
        for identifier, question in queries:
            started = time.perf_counter_ns()
            vector = await asyncio.to_thread(encoder.encode, [question], "query")
            embedding_ms = (time.perf_counter_ns() - started) / 1e6
            parallel_started = time.perf_counter_ns()
            dense, lexical = await asyncio.gather(
                timed_dense(http, vector[0]), timed_bm25(bm25, question)
            )
            retrieval_ms = (time.perf_counter_ns() - parallel_started) / 1e6
            fused_started = time.perf_counter_ns()
            fused = rrf(dense[0], lexical[0], limit=CANDIDATE_LIMIT)
            fusion_ms = (time.perf_counter_ns() - fused_started) / 1e6
            reranking_ms = 0.0
            final_hits = fused[:5]
            if reranker:
                reranking_started = time.perf_counter_ns()
                final_hits = await asyncio.to_thread(rerank, question, fused, reranker)
                reranking_ms = (time.perf_counter_ns() - reranking_started) / 1e6
            evidence = evidence_from_hits([complete_context(hit, sections) for hit in final_hits])
            generation_started = time.perf_counter_ns()
            raw = ""
            validation_ms = 0.0
            if not relevant(question, evidence):
                first_token_ms = None
                generation_ms = 0.0
                result = generator._abstain("insufficient_relevance")
            elif hasattr(raw_generator, "generate_with_timings"):
                raw, first_token_ms, generation_ms = raw_generator.generate_with_timings(
                    question, evidence
                )
                validation_started = time.perf_counter_ns()
                result = generator.validate(question, evidence, raw)
                validation_ms = (time.perf_counter_ns() - validation_started) / 1e6
            else:
                first_token_ms = None
                result = generator.answer(question, evidence)
                generation_ms = (time.perf_counter_ns() - generation_started) / 1e6
            traces.append(
                {
                    "id": identifier,
                    "question": question,
                    "raw_prediction": raw,
                    **({"model_output": raw_generator.raw_output if raw else ""} if native else {}),
                    "status": result.status,
                    "answer": result.answer,
                    "abstention_reason": result.abstention_reason,
                    "citations": list(result.citations),
                    "contexts": [item.content for item in evidence],
                    "evidence": [asdict(item) for item in evidence],
                    "retrieved_codes": [item.code for item in evidence],
                    "timing_ms": {
                        "embedding": round(embedding_ms, 3),
                        "dense": round(dense[1], 3),
                        "bm25": round(lexical[1], 3),
                        "retrieval_parallel": round(retrieval_ms, 3),
                        "fusion": round(fusion_ms, 3),
                        "reranking": round(reranking_ms, 3),
                        "first_token": round(first_token_ms, 3) if first_token_ms else None,
                        "generation": round(generation_ms, 3),
                        "validation": round(validation_ms, 3),
                        "complete_response": round((time.perf_counter_ns() - started) / 1e6, 3),
                    },
                }
            )
    return {
        "evidence_status": "blind_predictions",
        "generator": type(raw_generator).__name__,
        "generation_model": getattr(raw_generator, "model_name", None),
        "generation_revision": getattr(raw_generator, "revision", None),
        "reranker": CrossEncoder.model_name if use_reranker else None,
        "collection": ALIAS,
        "points": 239,
        "traces": traces,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CACHE / "m4_grounded_traces.json")
    models = parser.add_mutually_exclusive_group()
    models.add_argument(
        "--transformer", action="store_true", help="Use the configured local Transformers model"
    )
    parser.add_argument("--rerank", action="store_true")
    models.add_argument("--native", action="store_true")
    parser.add_argument(
        "--native-model", choices=NativeInstruct.revisions, default=NativeInstruct.qwen_3b
    )
    parser.add_argument("--dataset", type=Path, default=DATA / "benchmark_candidates.json")
    arguments = parser.parse_args()
    asyncio.run(
        run(
            arguments.output,
            arguments.transformer,
            arguments.rerank,
            arguments.dataset,
            arguments.native,
            arguments.native_model,
        )
    )
