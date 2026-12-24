import asyncio
import csv
import unittest
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import SAMPLE, create_app


class ServiceChecks(unittest.TestCase):
    def setUp(self):
        self.pg = AsyncMock(return_value=True)
        self.qd = AsyncMock(return_value=True)
        app = create_app((self.pg, self.qd), timeout=0.1)
        self.client = self.enterContext(TestClient(app))

    def test_liveness_independent(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.pg.assert_not_awaited()
        self.qd.assert_not_awaited()

    def test_both_available(self):
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ready", "postgres": True, "qdrant": True})

    def test_database_error_sanitized(self):
        self.pg.side_effect = ConnectionError("sensitive info")
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("sensitive info", response.text)
        self.assertEqual(response.json(), {"status": "degraded", "postgres": False, "qdrant": True})

    def test_vector_timeout(self):
        async def stalled():
            await asyncio.sleep(5)
            return True

        self.qd.side_effect = stalled
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()["qdrant"])
        self.assertTrue(response.json()["postgres"])

    def test_catalog_matches_summaries(self):
        with (SAMPLE.parents[1] / "sources.csv").open(encoding="utf-8") as file:
            index = {row["code"]: row for row in csv.DictReader(file)}
        items = self.client.get("/api/v1/examples").json()
        self.assertEqual(len(items), 4)
        self.assertEqual({item["code"] for item in items}, {"30003", "30005", "30006", "30007"})
        for item in items:
            row = index[item["code"]]
            self.assertEqual((item["category"], item["source"]), (row["category"], row["url"]))
            self.assertEqual(item["kind"], "editorial_summary")
            self.assertTrue(item["content"].strip())

    def test_openapi_exposes_unavailable(self):
        paths = self.client.get("/openapi.json").json()["paths"]
        self.assertIn("503", paths["/ready"]["get"]["responses"])
