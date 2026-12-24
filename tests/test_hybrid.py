import unittest

from app.retrieval.hybrid import BM25, rrf, rerank, tokens


def point(identifier, code, content, category="destination"):
    return {
        "id": identifier,
        "payload": {
            "doc_id": f"twilio-{code}",
            "code": code,
            "title": f"Error {code}",
            "section": "Causes",
            "content": content,
            "category": category,
            "source": f"https://example.test/{code}",
        },
    }


class HybridTests(unittest.TestCase):
    def test_tokens_keep_codes_and_accents(self):
        self.assertEqual(tokens("Échec du code 30007."), ["échec", "du", "code", "30007"])

    def test_bm25_prefers_exact_code_and_supports_category_filter(self):
        index = BM25(
            [
                point("a", "30007", "Filtering by the carrier"),
                point("b", "30003", "The destination handset is unreachable"),
                point("c", "30018", "Filtering by the sender", "expediteur"),
            ]
        )
        self.assertEqual(index.search("30007")[0]["payload"]["code"], "30007")
        self.assertEqual(
            [hit["payload"]["code"] for hit in index.search("filtering", category="destination")],
            ["30007"],
        )

    def test_rrf_fuses_by_passage_id_and_keeps_ranks(self):
        dense = [
            {"id": "a", "score": 0.9, "payload": {"code": "30003"}},
            {"id": "b", "score": 0.8, "payload": {"code": "30007"}},
        ]
        lexical = [
            {"id": "b", "score": 4.0, "payload": {"code": "30007"}},
            {"id": "c", "score": 3.0, "payload": {"code": "30001"}},
        ]
        result = rrf(dense, lexical, k=60, limit=3)
        self.assertEqual([row["id"] for row in result], ["b", "a", "c"])
        self.assertEqual((result[0]["dense_rank"], result[0]["bm25_rank"]), (2, 1))
        self.assertAlmostEqual(result[0]["rrf_score"], 1 / 62 + 1 / 61)

    def test_rerank_returns_only_five_and_preserves_trace(self):
        candidates = [
            {"id": str(index), "rrf_score": 1 / (60 + index), "payload": {"code": str(index)}}
            for index in range(1, 7)
        ]

        class FakeReranker:
            def score(self, query, points):
                return [float(index) for index in range(len(points))]

        result = rerank("question", candidates, FakeReranker())
        self.assertEqual([row["id"] for row in result], ["6", "5", "4", "3", "2"])
        self.assertIn("rrf_score", result[0])
        self.assertIn("rerank_score", result[0])
