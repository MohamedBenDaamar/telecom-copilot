import json
import unittest
from unittest.mock import Mock

import httpx

from app.retrieval.benchmark import metrics, winner
from app.retrieval.corpus import catalog, parse, verify
from app.retrieval.index import ALIAS, ingest, passages, publish, search, split


def corpus():
    return [
        parse(row, f"# ERROR {row['code']}\n## Causes\n" + "message " * 80) for row in catalog()
    ]


class SegmentationTests(unittest.TestCase):
    def test_article_identity_and_empty_body(self):
        with self.assertRaises(ValueError):
            parse(catalog()[0], "# ERROR 00000\n## Causes\n" + "abc" * 100)
        with self.assertRaises(ValueError):
            parse(catalog()[0], "# ERROR 30003\n## Description\n")

    def test_strip_navigation_and_duplicate_lines(self):
        line = "A temporary message delivery failure occurred."
        page = f"# 30003\n## Causes\n{line}\n{line}\n## Related links\nIgnore me"
        doc = parse(catalog()[0], page)
        self.assertEqual(doc["sections"], [{"section": "Causes", "content": line}])

    def test_reject_incomplete_and_duplicate_documents(self):
        docs = corpus()
        for invalid in (docs[1:], [docs[0]] + docs[:-1]):
            with self.assertRaises(ValueError):
                verify(invalid)
        with self.assertRaises(ValueError):
            passages([docs[0], docs[0]], 256)

    def test_overlap_preserves_full_section(self):
        for text in ["réseau en panne\n" * 84, "é" * 1025, "abc", "x" * 256]:
            for size in [256, 512]:
                parts = list(split(text, size))
                self.assertEqual(parts[0][0], 0)
                self.assertEqual(text, parts[0][1] + "".join(s[64:] for _, s in parts[1:]))
                for start, s in parts:
                    self.assertEqual(s, text[start : start + len(s)])
                    self.assertLessEqual(len(s), size)
        with self.assertRaises(ValueError):
            list(split("abc", 64))

    def test_metrics_do_not_count_duplicates_or_sixth_place(self):
        found = ["a", "b", "b", "a", "a", "c"]
        self.assertEqual(metrics(["b", "c"], found), {"recall": 0.5, "rank": 2, "rr": 0.5})
        self.assertEqual(metrics(["c"], found), {"recall": 0, "rank": None, "rr": 0})

    def test_ranking_rule(self):
        first = dict(points=150, recall_at_5=0.9, mrr_at_5=0.5)
        for alternative in [
            dict(points=200),
            dict(recall_at_5=0.8, mrr_at_5=1),
            dict(mrr_at_5=0.4),
        ]:
            self.assertEqual(winner([{**first, **alternative}, first]), first)


class RetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_batch_replay_and_lost_write(self):
        saved = {}
        sizes = []
        model = Mock()
        model.encode.side_effect = lambda batch, kind: [[0.1] * 384 for _ in batch]

        def handler(request):
            path = request.url.path
            body = json.loads(request.content) if request.content else {}
            if path.endswith("/points"):
                self.assertEqual(request.url.params["wait"], "true")
                sizes.append(len(body["points"]))
                for point in body["points"]:
                    saved[point["id"]] = point["payload"]
                result = {"status": "completed"}
            elif path.endswith("/scroll"):
                results = [{"id": k, "payload": v} for k, v in saved.items()]
                result = dict(
                    points=results if not lose_point else results[:-1], next_page_offset=None
                )
            else:
                result = {}
            return httpx.Response(200, json=dict(status="ok", result=result))

        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(handler)
        ) as http:
            lose_point = False
            docs = corpus()
            name, count = await ingest(http, model, docs, 256)
            self.assertEqual(max(sizes), 64)
            self.assertEqual(sum(sizes), count)
            self.assertEqual(await ingest(http, model, docs, 256), (name, count))
            self.assertEqual(len(saved), count)
            lose_point = True
            with self.assertRaisesRegex(RuntimeError, "differ"):
                await ingest(http, model, docs, 256)

    async def test_alias_switch_and_search_filter(self):
        requests = []

        def handler(request):
            requests.append(
                (request.url.path, json.loads(request.content) if request.content else {})
            )
            result = dict(aliases=[dict(alias_name=ALIAS, collection_name="previous")], points=[])
            return httpx.Response(200, json=dict(status="ok", result=result))

        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(handler)
        ) as http:
            await publish(http, "next")
            await search(http, [0.1] * 384, category="destination")
        self.assertEqual(len(requests), 3)
        self.assertEqual(
            requests[1],
            (
                "/collections/aliases",
                {
                    "actions": [
                        {"delete_alias": {"alias_name": ALIAS}},
                        {"create_alias": {"collection_name": "next", "alias_name": ALIAS}},
                    ]
                },
            ),
        )
        path, body = requests[2]
        self.assertEqual(path, f"/collections/{ALIAS}/points/query")
        self.assertEqual(body["limit"], 5)
        self.assertEqual(
            body["filter"]["must"], [{"key": "category", "match": {"value": "destination"}}]
        )
