import json
import math
import statistics
import unittest

from app.retrieval.benchmark import metrics
from app.retrieval.corpus import DATA, digest
from app.retrieval.hybrid import CANDIDATE_LIMIT, RESULT_LIMIT, RRF_K


class M3BenchmarkRecord(unittest.TestCase):
    def test_record_recalculates_metrics_and_rrf_from_rankings(self):
        cases = json.loads((DATA / "retrieval_eval.json").read_text(encoding="utf-8"))
        report = json.loads((DATA.parent / "docs/benchmarks/m3.json").read_text(encoding="utf-8"))
        self.assertEqual((report["documents"], report["points"]), (34, 239))
        self.assertEqual(report["questions_sha256"], digest(cases))
        self.assertEqual(report["reranker"], "BAAI/bge-reranker-base")
        self.assertEqual(
            (report["rrf_k"], report["candidate_limit"], report["result_limit"]),
            (RRF_K, CANDIDATE_LIMIT, RESULT_LIMIT),
        )
        self.assertEqual(len(report["cases"]), len(cases))
        for case, row in zip(cases, report["cases"], strict=True):
            self.assertEqual(case["id"], row["id"])
            self.assertEqual(row["expected"], case["expected"])
            dense = row["ranks"]["dense"]
            bm25 = row["ranks"]["bm25"]
            fused = row["ranks"]["rrf"]
            reranked = row["ranks"]["reranked"]
            self.assertEqual(len(dense), CANDIDATE_LIMIT)
            self.assertLessEqual(len(bm25), CANDIDATE_LIMIT)
            self.assertEqual(len(fused), CANDIDATE_LIMIT)
            self.assertEqual(len(reranked), RESULT_LIMIT)

            for mode in ("dense", "rrf", "reranked"):
                recalculated = metrics(case["expected"], row[mode]["codes"])
                for key, value in recalculated.items():
                    self.assertEqual(row[mode][key], value, msg=f"{case['id']} {mode} {key}")

            dense_by_id = {hit["id"]: hit["rank"] for hit in dense}
            bm25_by_id = {hit["id"]: hit["rank"] for hit in bm25}
            expected_scores = {
                identifier: sum(
                    1 / (RRF_K + rank)
                    for rank in (dense_by_id.get(identifier), bm25_by_id.get(identifier))
                    if rank is not None
                )
                for identifier in set(dense_by_id) | set(bm25_by_id)
            }
            expected_order = sorted(
                expected_scores, key=lambda identifier: (-expected_scores[identifier], identifier)
            )[:CANDIDATE_LIMIT]
            self.assertEqual([hit["id"] for hit in fused], expected_order)
            previous = float("inf")
            for hit in fused:
                expected_score = expected_scores[hit["id"]]
                self.assertEqual(hit["dense_rank"], dense_by_id.get(hit["id"]))
                self.assertEqual(hit["bm25_rank"], bm25_by_id.get(hit["id"]))
                self.assertTrue(math.isclose(hit["rrf_score"], expected_score, rel_tol=1e-12))
                self.assertTrue(math.isclose(hit["score"], expected_score, rel_tol=1e-12))
                self.assertLessEqual(hit["rrf_score"], previous)
                previous = hit["rrf_score"]
            self.assertTrue({hit["id"] for hit in reranked} <= set(expected_scores))

            timing = row["timing_ms"]
            self.assertGreaterEqual(timing["encode"], 0)
            self.assertGreaterEqual(timing["parallel_and_fusion"], 0)
            self.assertGreaterEqual(timing["rerank"], 0)
            self.assertGreaterEqual(timing["total"], timing["encode"])

        aggregate = report["aggregate"]
        for mode, prefix in (("dense", "dense"), ("rrf", "rrf"), ("reranked", "reranked")):
            self.assertAlmostEqual(
                aggregate[f"{prefix}_recall_at_5"],
                statistics.mean(row[mode]["recall"] for row in report["cases"]),
            )
            self.assertAlmostEqual(
                aggregate[f"{prefix}_mrr_at_5"],
                statistics.mean(row[mode]["rr"] for row in report["cases"]),
            )
        for key in ("encode", "parallel", "rerank", "total"):
            timing = aggregate["timing"][key]
            self.assertGreaterEqual(timing["median_ms"], 0)
            self.assertGreaterEqual(timing["p95_ms"], timing["median_ms"])
            if key == "rerank":
                values = [row["timing_ms"]["rerank"] for row in report["cases"]]
                self.assertEqual(timing["median_ms"], round(statistics.median(values), 3))
