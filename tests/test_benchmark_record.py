"""Recompute the published measurements from the recorded top five codes."""

import json
import statistics
import unittest

from app.retrieval.benchmark import SIZES, metrics, winner
from app.retrieval.corpus import DATA, catalog, digest
from app.retrieval.encoder import DIM, REVISION
from app.retrieval.index import BATCH, OVERLAP


class BenchmarkRecord(unittest.TestCase):
    def test_recompute_scores_from_rankings(self):
        cases = json.loads((DATA / "retrieval_eval.json").read_text(encoding="utf-8"))
        report = json.loads((DATA.parent / "docs/benchmarks/m2.json").read_text(encoding="utf-8"))
        sources = {r["code"]: r["category"] for r in catalog()}
        self.assertEqual(len(sources), report["documents"])
        self.assertEqual(digest(cases), report["questions_sha256"])
        self.assertEqual(len(cases), 10)
        self.assertEqual(report["dimensions"], DIM)
        self.assertEqual(report["revision"], REVISION)
        self.assertEqual(report["max_batch"], BATCH)
        self.assertEqual(report["overlap_chars"], OVERLAP)
        runs = report["experiments"]
        self.assertEqual(tuple(row["size"] for row in runs), SIZES)
        for run in runs:
            for case, hit in zip(cases, run["cases"], strict=True):
                self.assertEqual(case["id"], hit["id"])
                self.assertEqual(len(hit["codes"]), 5)
                self.assertTrue(set(hit["codes"]) <= sources.keys())
                for key, score in metrics(case["expected"], hit["codes"]).items():
                    self.assertEqual(hit[key], score)
            for metric, key in (("recall_at_5", "recall"), ("mrr_at_5", "rr")):
                self.assertAlmostEqual(run[metric], statistics.mean(h[key] for h in run["cases"]))
        self.assertEqual(winner(runs)["size"], report["selected"])
        self.assertEqual(winner(runs)["points"], report["reindexed"])
        self.assertEqual([sources[c] for c in report["filtered_codes"]], ["destination"] * 5)
