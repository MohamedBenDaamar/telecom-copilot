"""Generate grounded draft traces from the live 239-passage collection."""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import ExtractiveGenerator, GroundedAnswerGenerator, evidence_from_hits
from app.retrieval.corpus import CACHE, DATA
from app.retrieval.encoder import Encoder
from app.retrieval.hybrid import BM25, hybrid_search
from app.retrieval.index import ALIAS, client, inventory


async def run(output: Path, use_transformer: bool = False):
    cases = json.loads((DATA / "benchmark_candidates.json").read_text(encoding="utf-8"))
    model_generator = None
    if use_transformer:
        from app.generation import LocalTransformersGenerator

        model_generator = LocalTransformersGenerator()
    generator = GroundedAnswerGenerator(model_generator or ExtractiveGenerator())
    encoder = Encoder()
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
            retrieval = await hybrid_search(http, vector[0], case["question"], bm25)
            evidence = evidence_from_hits(retrieval["rrf"][:5])
            generation_started = time.perf_counter_ns()
            result = generator.answer(case["question"], evidence)
            generation_ms = (time.perf_counter_ns() - generation_started) / 1e6
            traces.append(
                {
                    "id": case["id"],
                    "question": case["question"],
                    "status": result.status,
                    "answer": result.answer,
                    "abstention_reason": result.abstention_reason,
                    "citations": list(result.citations),
                    "contexts": [item.content for item in evidence],
                    "retrieved_codes": [item.code for item in evidence],
                    "timing_ms": {
                        "generation": round(generation_ms, 3),
                        "total": round((time.perf_counter_ns() - started) / 1e6, 3),
                    },
                }
            )
    document = {
        "evidence_status": "candidate_draft_not_human_reviewed",
        "generator": "local_transformers" if use_transformer else "extractive_grounded",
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
    arguments = parser.parse_args()
    asyncio.run(run(arguments.output, arguments.transformer))
