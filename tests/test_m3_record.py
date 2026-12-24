import json
import statistics
import unittest

from app.retrieval.corpus import DATA, digest
from app.retrieval.hybrid import CANDIDATE_LIMIT, RESULT_LIMIT, RRF_K


class M3BenchmarkRecord(unittest.TestCase):
    def test_record_contains_complete_real_corpus_trace(self):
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
            self.assertEqual(len(row["ranks"]["dense"]), CANDIDATE_LIMIT)
            self.assertLessEqual(len(row["ranks"]["bm25"]), CANDIDATE_LIMIT)
            self.assertEqual(len(row["ranks"]["rrf"]), CANDIDATE_LIMIT)
            self.assertEqual(len(row["ranks"]["reranked"]), RESULT_LIMIT)
            for mode in ("dense", "rrf", "reranked"):
                observed = [row[mode]["codes"]]
                self.assertEqual(
                    row[mode]["recall"],
                    len(set(case["expected"]).intersection(observed[0])) / len(case["expected"]),
                )
        timing = report["aggregate"]["timing"]
        for key in ("encode", "parallel", "rerank", "total"):
            self.assertGreaterEqual(timing[key]["median_ms"], 0)
            self.assertGreaterEqual(timing[key]["p95_ms"], timing[key]["median_ms"])
        self.assertAlmostEqual(
            report["aggregate"]["rrf_recall_at_5"],
            statistics.mean(row["rrf"]["recall"] for row in report["cases"]),
        )
