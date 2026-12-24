"""Measure the three M4 retrieval modes on the 15-question review draft.

The output is explicitly a draft retrieval experiment: expected sources come
from the unreviewed candidate file and must not be presented as golden-set
validation.  M3's receipt is never overwritten.
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.benchmark import metrics, timings
from app.retrieval.corpus import CACHE, DATA, digest
from app.retrieval.encoder import DIM, MODEL, REVISION, Encoder
from app.retrieval.hybrid import BM25, CANDIDATE_LIMIT, CrossEncoder, rerank, rrf
from app.retrieval.index import ALIAS, client, inventory, search


def expected_codes(case):
    return [source.rsplit("/", 1)[-1] for source in case["sources"]]


def compact(hits):
    return [
        {
            "rank": rank,
            "id": hit["id"],
            "code": hit["payload"]["code"],
            "score": hit.get("score"),
            **{
                key: hit[key]
                for key in ("dense_rank", "bm25_rank", "rrf_score", "rerank_score")
                if key in hit
            },
        }
        for rank, hit in enumerate(hits, 1)
    ]


async def run(output: Path):
    cases = json.loads((DATA / "benchmark_candidates.json").read_text(encoding="utf-8"))
    if len(cases) != 15 or any(not case.get("sources") for case in cases):
        raise ValueError("M4 requires the 15 non-reviewed candidate questions")
    model = Encoder()
    reranker = CrossEncoder()
    async with client() as http:
        points = await inventory(http, ALIAS)
        point_list = [
            {"id": identifier, "payload": payload} for identifier, payload in points.items()
        ]
        bm25 = BM25(point_list)
        rows = []
        timing_values = {key: [] for key in ("encode", "dense", "bm25", "rrf", "rerank", "total")}
        for case in cases:
            total_start = time.perf_counter_ns()
            encode_start = time.perf_counter_ns()
            vector = await asyncio.to_thread(model.encode, [case["question"]], "query")
            encode_ms = (time.perf_counter_ns() - encode_start) / 1e6

            dense_start = time.perf_counter_ns()
            dense = await search(http, vector[0], name=ALIAS, limit=CANDIDATE_LIMIT)
            dense_ms = (time.perf_counter_ns() - dense_start) / 1e6
            bm25_start = time.perf_counter_ns()
            lexical = await asyncio.to_thread(bm25.search, case["question"], limit=CANDIDATE_LIMIT)
            bm25_ms = (time.perf_counter_ns() - bm25_start) / 1e6
            rrf_start = time.perf_counter_ns()
            fused = rrf(dense, lexical, limit=CANDIDATE_LIMIT)
            rrf_ms = (time.perf_counter_ns() - rrf_start) / 1e6
            rerank_start = time.perf_counter_ns()
            reranked = await asyncio.to_thread(rerank, case["question"], fused, reranker)
            rerank_ms = (time.perf_counter_ns() - rerank_start) / 1e6
            total_ms = (time.perf_counter_ns() - total_start) / 1e6
            values = {
                "encode": encode_ms,
                "dense": dense_ms,
                "bm25": bm25_ms,
                "rrf": rrf_ms,
                "rerank": rerank_ms,
                "total": total_ms,
            }
            for key, value in values.items():
                timing_values[key].append(value)
            expected = expected_codes(case)
            modes = {
                "dense": dense[:5],
                "rrf": fused[:5],
                "reranked": reranked,
            }
            rows.append(
                {
                    "id": case["id"],
                    "expected": expected,
                    "question": case["question"],
                    "modes": {
                        mode: {
                            "codes": [hit["payload"]["code"] for hit in hits],
                            **metrics(expected, [hit["payload"]["code"] for hit in hits]),
                        }
                        for mode, hits in modes.items()
                    },
                    "ranks": {
                        "dense": compact(dense),
                        "bm25": compact(lexical),
                        "rrf": compact(fused),
                        "reranked": compact(reranked),
                    },
                    "timing_ms": {key: round(value, 3) for key, value in values.items()},
                }
            )
            print(
                f"{case['id']} dense={rows[-1]['modes']['dense']['codes']} "
                f"rrf={rows[-1]['modes']['rrf']['codes']} "
                f"reranked={rows[-1]['modes']['reranked']['codes']}",
                flush=True,
            )

    result = {
        "evidence_status": "candidate_draft_not_human_reviewed",
        "documents": len({payload["doc_id"] for payload in points.values()}),
        "points": len(points),
        "questions": len(cases),
        "passages_sha256": digest([payload for _, payload in sorted(points.items())]),
        "questions_sha256": digest(cases),
        "embedding_model": MODEL,
        "embedding_revision": REVISION,
        "dimensions": DIM,
        "reranker": CrossEncoder.model_name,
        "candidate_limit": CANDIDATE_LIMIT,
        "result_limit": 5,
        "cases": rows,
        "aggregate": {
            f"{mode}_{metric}_at_5": statistics.mean(row["modes"][mode][metric] for row in rows)
            for mode in ("dense", "rrf", "reranked")
            for metric in ("recall", "rr")
        },
        "timing": {key: timings(values) for key, values in timing_values.items()},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        "M4_RETRIEVAL_RESULT=" + json.dumps(result, ensure_ascii=False, separators=(",", ":")),
        flush=True,
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CACHE / "m4_retrieval.json")
    asyncio.run(run(parser.parse_args().output))
