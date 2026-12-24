"""Compare dense, BM25+RRF and cross-encoder retrieval on the development set."""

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
from app.retrieval.hybrid import BM25, CANDIDATE_LIMIT, CrossEncoder, hybrid_search, rerank
from app.retrieval.index import ALIAS, client, inventory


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


async def run(output: Path, no_rerank: bool = False):
    cases = json.loads((DATA / "retrieval_eval.json").read_text(encoding="utf-8"))
    model = Encoder()
    reranker = None if no_rerank else CrossEncoder()
    async with client() as http:
        points = await inventory(http, ALIAS)
        point_list = [
            {"id": identifier, "payload": payload} for identifier, payload in points.items()
        ]
        bm25 = BM25(point_list)
        rows = []
        timings_by_mode = {"encode": [], "parallel": [], "rerank": [], "total": []}
        for case in cases:
            total_start = time.perf_counter_ns()
            encode_start = time.perf_counter_ns()
            vector = await asyncio.to_thread(model.encode, [case["question"]], "query")
            encode_ms = (time.perf_counter_ns() - encode_start) / 1e6
            retrieval_start = time.perf_counter_ns()
            trace = await hybrid_search(
                http,
                vector[0],
                case["question"],
                bm25,
                candidates=CANDIDATE_LIMIT,
            )
            retrieval_ms = (time.perf_counter_ns() - retrieval_start) / 1e6
            rerank_start = time.perf_counter_ns()
            if reranker:
                trace["reranked"] = await asyncio.to_thread(
                    rerank, case["question"], trace["rrf"], reranker
                )
            rerank_ms = (time.perf_counter_ns() - rerank_start) / 1e6
            total_ms = (time.perf_counter_ns() - total_start) / 1e6
            timings_by_mode["encode"].append(encode_ms)
            timings_by_mode["parallel"].append(retrieval_ms)
            timings_by_mode["rerank"].append(rerank_ms)
            timings_by_mode["total"].append(total_ms)
            dense = trace["dense"][:5]
            final = trace["reranked"] if reranker else trace["rrf"][:5]
            rows.append(
                {
                    "id": case["id"],
                    "expected": case["expected"],
                    "dense": {
                        "codes": [hit["payload"]["code"] for hit in dense],
                        **metrics(case["expected"], [hit["payload"]["code"] for hit in dense]),
                    },
                    "rrf": {
                        "codes": [hit["payload"]["code"] for hit in trace["rrf"][:5]],
                        **metrics(
                            case["expected"], [hit["payload"]["code"] for hit in trace["rrf"][:5]]
                        ),
                    },
                    "reranked": {
                        "codes": [hit["payload"]["code"] for hit in final],
                        **metrics(case["expected"], [hit["payload"]["code"] for hit in final]),
                    },
                    "ranks": {key: compact(value) for key, value in trace.items()},
                    "timing_ms": {
                        "encode": round(encode_ms, 3),
                        "parallel_and_fusion": round(retrieval_ms, 3),
                        "rerank": round(rerank_ms, 3),
                        "total": round(total_ms, 3),
                    },
                }
            )
            print(
                f"{case['id']} dense={rows[-1]['dense']['codes']} "
                f"rrf={rows[-1]['rrf']['codes']} reranked={rows[-1]['reranked']['codes']}",
                flush=True,
            )
    result = {
        "documents": len({payload["doc_id"] for payload in points.values()}),
        "points": len(points),
        "questions": len(cases),
        "passages_sha256": digest(
            [payload for _, payload in sorted(points.items(), key=lambda item: item[0])]
        ),
        "questions_sha256": digest(cases),
        "embedding_model": MODEL,
        "embedding_revision": REVISION,
        "dimensions": DIM,
        "bm25": {"k1": bm25.k1, "b": bm25.b},
        "rrf_k": 60,
        "candidate_limit": CANDIDATE_LIMIT,
        "result_limit": 5,
        "reranker": None if no_rerank else CrossEncoder.model_name,
        "cases": rows,
        "aggregate": {
            "dense_recall_at_5": statistics.mean(row["dense"]["recall"] for row in rows),
            "rrf_recall_at_5": statistics.mean(row["rrf"]["recall"] for row in rows),
            "reranked_recall_at_5": statistics.mean(row["reranked"]["recall"] for row in rows),
            "dense_mrr_at_5": statistics.mean(row["dense"]["rr"] for row in rows),
            "rrf_mrr_at_5": statistics.mean(row["rrf"]["rr"] for row in rows),
            "reranked_mrr_at_5": statistics.mean(row["reranked"]["rr"] for row in rows),
            "timing": {key: timings(values) for key, values in timings_by_mode.items()},
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("M3_RESULT=" + json.dumps(result, ensure_ascii=False, separators=(",", ":")), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CACHE / "m3.json")
    parser.add_argument("--no-rerank", action="store_true", help="Only debug dense and RRF stages")
    args = parser.parse_args()
    asyncio.run(run(args.output, args.no_rerank))
