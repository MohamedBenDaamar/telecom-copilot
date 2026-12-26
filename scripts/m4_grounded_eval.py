"""Generate grounded draft traces from the live 239-passage collection."""

import argparse
import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import complete_context
from scripts.m4_legacy import (
    ExtractiveGenerator,
    GroundedAnswerGenerator,
    NativeInstruct,
    relevant,
    evidence_from_hits,
)
from app.retrieval.corpus import CACHE, DATA, digest
from app.retrieval.encoder import Encoder
from app.retrieval.hybrid import BM25, CANDIDATE_LIMIT, CrossEncoder, rerank, rrf
from scripts.legacy_ranking import section_rank
from app.retrieval.index import ALIAS, client, inventory, search


RETRY_POLICY = "one_retry_for_unusable_completion_only"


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
    native_model=NativeInstruct.qwen_4b,
    dense_only=False,
    section_aware=False,
):
    if output.exists():
        raise FileExistsError(output)
    cases = json.loads(dataset.read_text(encoding="utf-8"))
    queries = [(case["id"], case["question"]) for case in cases]
    document = await predict(
        queries, use_transformer, use_reranker, native, native_model, dense_only, section_aware
    )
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


def answer_trace(
    identifier, question, evidence, proposer, validator, *, repair=False, eligible=None
):
    """Keep every proposal and require the complete grounding check after each attempt."""
    attempts = []
    first_token = None
    generation_ms = validation_ms = 0.0
    result = validator._abstain("insufficient_relevance")
    started = time.perf_counter_ns()
    if eligible is None:
        eligible = relevant(question, evidence)
    if eligible and evidence:
        for attempt in range(2 if repair else 1):
            options = {"repair_reason": result.abstention_reason} if attempt else {}
            before = (time.perf_counter_ns() - started) / 1e6
            raw, first, elapsed = proposer.generate_with_timings(question, evidence, **options)
            if first_token is None and first is not None:
                first_token = before + first
            generation_ms += elapsed
            start_check = time.perf_counter_ns()
            result = validator.validate(question, evidence, raw)
            validation_ms += (time.perf_counter_ns() - start_check) / 1e6
            attempts.append(
                {
                    "raw_prediction": raw,
                    "model_output": getattr(proposer, "raw_output", None),
                    "abstention_reason": result.abstention_reason,
                }
            )
            # Retry an unusable completion. A rejected factual proposal is a final abstention.
            if (
                result.abstention_reason != "generator_abstained"
                or getattr(proposer, "retryable_output", False) is not True
            ):
                break
    return {
        "id": identifier,
        "question": question,
        "attempts": attempts,
        **({"model_output": attempts[-1]["model_output"] if attempts else ""} if repair else {}),
        "raw_prediction": attempts[-1]["raw_prediction"] if attempts else "",
        **result.as_dict(),
        "citations": list(result.citations),
        "contexts": [item.content for item in evidence],
        "evidence": [asdict(item) for item in evidence],
        "retrieved_codes": [item.code for item in evidence],
        "timing_ms": {
            "first_token": round(first_token, 3) if first_token is not None else None,
            "generation": round(generation_ms, 3),
            "validation": round(validation_ms, 3),
        },
    }


def evidence_hash(traces):
    return digest([{k: row[k] for k in ("id", "question", "evidence")} for row in traces])


async def predict(
    queries,
    use_transformer,
    use_reranker,
    native,
    native_model,
    dense_only=False,
    section_aware=False,
):
    """Inference accepts (id, question) pairs and has no dataset or reference argument."""
    if section_aware and (dense_only or use_reranker):
        raise ValueError("Section-aware retrieval requires hybrid RRF alone")
    if dense_only and use_reranker:
        raise ValueError("Dense-only mode cannot rerank")
    snapshot = json.loads((CACHE / "twilio.json").read_text())["documents"]
    sections = {
        (doc["source"], s["section"]): s["content"] for doc in snapshot for s in doc["sections"]
    }
    model_generator = None
    if use_transformer:
        from scripts.m4_legacy import LocalTransformersGenerator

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
        bm25 = (
            None
            if dense_only
            else BM25(
                [{"id": identifier, "payload": payload} for identifier, payload in points.items()]
            )
        )
        traces = []
        for identifier, question in queries:
            started = time.perf_counter_ns()
            vector = await asyncio.to_thread(encoder.encode, [question], "query")
            embedding_ms = (time.perf_counter_ns() - started) / 1e6
            parallel_started = time.perf_counter_ns()
            fusion_ms = reranking_ms = bm25_ms = 0.0
            if dense_only:
                hits, dense_ms = await timed_dense(http, vector[0])
                retrieval_ms = (time.perf_counter_ns() - parallel_started) / 1e6
                final_hits = hits[:5]
            else:
                dense, lexical = await asyncio.gather(
                    timed_dense(http, vector[0]), timed_bm25(bm25, question)
                )
                retrieval_ms = (time.perf_counter_ns() - parallel_started) / 1e6
                dense_ms, bm25_ms = dense[1], lexical[1]
                fused_started = time.perf_counter_ns()
                fused = rrf(dense[0], lexical[0], limit=CANDIDATE_LIMIT)
                fusion_ms = (time.perf_counter_ns() - fused_started) / 1e6
                final_hits = fused[:5]
            if section_aware:
                ranking_started = time.perf_counter_ns()
                final_hits = section_rank(question, fused)[:5]
                reranking_ms = (time.perf_counter_ns() - ranking_started) / 1e6
            if reranker:
                reranking_started = time.perf_counter_ns()
                final_hits = await asyncio.to_thread(rerank, question, fused, reranker)
                reranking_ms = (time.perf_counter_ns() - reranking_started) / 1e6
            evidence = evidence_from_hits([complete_context(hit, sections) for hit in final_hits])
            before_model = (time.perf_counter_ns() - started) / 1e6
            row = answer_trace(
                identifier, question, evidence, raw_generator, generator, repair=native
            )
            timing = row["timing_ms"]
            timing.update(
                {
                    "embedding": round(embedding_ms, 3),
                    "dense": round(dense_ms, 3),
                    "bm25": round(bm25_ms, 3),
                    "retrieval_parallel": round(retrieval_ms, 3),
                    "fusion": round(fusion_ms, 3),
                    "reranking": round(reranking_ms, 3),
                    "request_first_token": None
                    if timing["first_token"] is None
                    else round(before_model + timing["first_token"], 3),
                    "complete_response": round((time.perf_counter_ns() - started) / 1e6, 3),
                }
            )
            if section_aware:
                row["rrf_candidates"] = [
                    {
                        "id": h["id"],
                        "code": h["payload"]["code"],
                        "section": h["payload"]["section"],
                        "dense_rank": h["dense_rank"],
                        "bm25_rank": h["bm25_rank"],
                        "score": h["score"],
                    }
                    for h in fused
                ]
            traces.append(row)
    mode, retrieval = "B", "rrf"
    if dense_only:
        mode, retrieval = "A", "dense"
    elif section_aware:
        mode, retrieval = "S", "rrf_sections"
    elif use_reranker:
        mode, retrieval = "C", "rrf_reranked"
    return {
        "evidence_status": "blind_predictions",
        "retry_policy": RETRY_POLICY if native else "none",
        "configuration": mode if native else None,
        "retrieval": retrieval,
        "evidence_sha256": evidence_hash(traces),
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
    retrieval = parser.add_mutually_exclusive_group()
    retrieval.add_argument("--rerank", action="store_true")
    retrieval.add_argument("--dense-only", action="store_true")
    retrieval.add_argument("--section-aware", action="store_true")
    models.add_argument("--native", action="store_true")
    parser.add_argument(
        "--native-model", choices=NativeInstruct.revisions, default=NativeInstruct.qwen_4b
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
            arguments.dense_only,
            arguments.section_aware,
        )
    )
