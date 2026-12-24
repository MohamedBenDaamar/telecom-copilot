import json
import tempfile
import unittest
from pathlib import Path

from scripts.ragas_eval import fingerprint, load_reviewed_golden, load_traces


def golden_cases():
    return [
        {
            "id": f"G-{index:02d}",
            "question": f"Question de test {index}",
            "answerable": True,
            "reference": "Réponse relue.",
            "expected_codes": ["30003"],
            "sources": ["https://www.twilio.com/docs/api/errors/30003"],
            "human_reviewed": True,
            "reviewed_on": "2026-12-25",
            "review_decision": "ACCEPTED",
        }
        for index in range(15)
    ]


def trace_document(cases):
    return {
        "questions_sha256": fingerprint(cases),
        "traces": [
            {
                "id": case["id"],
                "question": case["question"],
                "expected_codes": case["expected_codes"],
                "status": "answered",
                "answer": "La destination est injoignable [C1].",
                "contexts": ["La destination est injoignable."],
                "citations": [
                    {
                        "citation_id": "C1",
                        "code": "30003",
                        "source": "https://www.twilio.com/docs/api/errors/30003",
                        "content": "La destination est injoignable.",
                    }
                ],
            }
            for case in cases
        ],
    }


class RagasGuardTests(unittest.TestCase):
    def write_json(self, directory, name, value):
        path = Path(directory) / name
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def test_review_guard_rejects_unreviewed_cases(self):
        cases = golden_cases()
        cases[0]["human_reviewed"] = False
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                load_reviewed_golden(self.write_json(directory, "golden.json", cases))

    def test_trace_question_mismatch_is_rejected(self):
        cases = golden_cases()
        traces = trace_document(cases)
        traces["traces"][0]["question"] = "Une autre question"
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                load_traces(self.write_json(directory, "traces.json", traces), cases)

    def test_stale_receipt_is_rejected(self):
        cases = golden_cases()
        traces = trace_document(cases)
        traces["questions_sha256"] = "stale"
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                load_traces(self.write_json(directory, "traces.json", traces), cases)

    def test_duplicate_ids_are_rejected(self):
        cases = golden_cases()
        traces = trace_document(cases)
        traces["traces"][1]["id"] = traces["traces"][0]["id"]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                load_traces(self.write_json(directory, "traces.json", traces), cases)

    def test_invalid_citation_mapping_is_rejected(self):
        cases = golden_cases()
        traces = trace_document(cases)
        traces["traces"][0]["citations"][0]["code"] = "30007"
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                load_traces(self.write_json(directory, "traces.json", traces), cases)
