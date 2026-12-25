import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from scripts.ragas_eval import (
    build_local_models,
    evaluate_file,
    evaluate_populations,
    CONTEXT_METRICS,
    ANSWER_METRICS,
    fingerprint,
    load_reviewed_golden,
    load_traces,
)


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
            "reviewed_on": date.today().isoformat(),
            "review_decision": "ACCEPTED",
        }
        for index in range(15)
    ]


def trace_document(cases):
    return {
        "evidence_status": "blind_predictions",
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

    def test_quality_and_abstention_populations(self):
        cases = golden_cases()
        for case in cases[:2]:
            case.update(answerable=False, sources=[], expected_codes=[])
        document = trace_document(cases)
        for i in (0, 2):
            document["traces"][i].update(
                status="abstained",
                answer="Preuves insuffisantes.",
                citations=[],
                abstention_reason="insufficient_relevance",
            )
        with tempfile.TemporaryDirectory() as directory:
            rows, outcomes = load_traces(self.write_json(directory, "receipt", document), cases)
        self.assertEqual(len(rows), 13)
        self.assertNotIn("response", rows[0])
        self.assertEqual(sum("response" in row for row in rows), 12)
        self.assertEqual(outcomes["correct_abstention"], ["G-00"])
        self.assertEqual(outcomes["false_answer"], ["G-01"])
        self.assertEqual(outcomes["missed"], ["G-02"])

    def test_answer_trace_cannot_swap_retrieved_code(self):
        cases = golden_cases()
        document = trace_document(cases)
        document["traces"][0]["retrieved_codes"] = ["30007"]
        with (
            tempfile.TemporaryDirectory() as directory,
            self.assertRaisesRegex(ValueError, "retrieved code"),
        ):
            load_traces(self.write_json(directory, "receipt", document), cases)

    def test_claim_cannot_name_different_code_from_its_marker(self):
        cases = golden_cases()
        document = trace_document(cases)
        document["traces"][0]["answer"] = "Le code 30007 concerne le filtrage [C1]."
        with (
            tempfile.TemporaryDirectory() as directory,
            self.assertRaisesRegex(ValueError, "claim citation"),
        ):
            load_traces(self.write_json(directory, "receipt", document), cases)

    def test_structured_context_reaches_quality_evaluator(self):
        cases = golden_cases()
        document = trace_document(cases)
        trace = document["traces"][0]
        citation = trace["citations"][0]
        citation.update(title="30003: Unreachable destination handset", section="Causes")
        trace["evidence"] = [dict(citation)]
        with tempfile.TemporaryDirectory() as directory:
            rows, _ = load_traces(self.write_json(directory, "receipt", document), cases)
            self.assertIn(citation["title"], rows[0]["retrieved_contexts"][0])
            citation["title"] = "Different title"
            with self.assertRaisesRegex(ValueError, "differs from retrieved evidence"):
                load_traces(self.write_json(directory, "receipt", document), cases)

    def test_legacy_label_conditioned_receipt_rejected_even_with_matching_digest(self):
        cases = golden_cases()
        document = trace_document(cases)
        document["evidence_status"] = "candidate_draft_not_human_reviewed"
        with (
            tempfile.TemporaryDirectory() as directory,
            self.assertRaisesRegex(ValueError, "blind inference"),
        ):
            load_traces(self.write_json(directory, "receipt", document), cases)

    def test_zero_answer_coverage_still_evaluates_context(self):
        cases = golden_cases()
        document = trace_document(cases)
        for row in document["traces"]:
            row.update(
                status="abstained",
                answer="Preuves insuffisantes.",
                citations=[],
                abstention_reason="no_evidence",
            )

        def measure(rows, **kwargs):
            def batch(inputs, metrics):
                self.assertEqual(metrics, CONTEXT_METRICS)
                self.assertEqual(len(inputs), 15)
                self.assertTrue(all("response" not in row for row in inputs))
                return [dict.fromkeys(metrics, 0.25) for row in inputs]

            return (*evaluate_populations(rows, batch), "mock", "mock")

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("scripts.ragas_eval.measure_rows", measure),
        ):
            result = evaluate_file(
                self.write_json(directory, "golden", cases),
                self.write_json(directory, "predictions", document),
                Path(directory) / "result",
            )
        self.assertEqual(result["answerable_coverage"], 0)
        self.assertEqual(len(result["scores"]), 15)
        self.assertEqual(len(result["outcomes"]["missed"]), 15)
        for name in ANSWER_METRICS:
            self.assertEqual(result["metrics"][name]["eligible"], 0)
            self.assertIsNone(result["metrics"][name]["mean"])
        for name in CONTEXT_METRICS:
            self.assertEqual(result["metrics"][name]["eligible"], 15)
            self.assertEqual(result["metrics"][name]["scored"], 15)
        self.assertEqual(result["missing_scores"], {})

    def test_interleaved_misses_and_nonfinite_metric_keep_original_positions(self):
        inputs = [
            {"user_input": "a", "response": "r1"},
            {"user_input": "b"},
            {"user_input": "c", "response": "r3"},
        ]

        def batch(rows, names):
            if names == CONTEXT_METRICS:
                self.assertEqual(rows, [{"user_input": k} for k in "abc"])
                return [dict.fromkeys(names, x) for x in [0, 0.5, 1]]
            self.assertEqual([row["response"] for row in rows], ["r1", "r3"])
            return [dict.fromkeys(names, x) for x in [1, float("nan")]]

        scores, summary = evaluate_populations(inputs, batch)
        self.assertEqual(scores[1], dict.fromkeys(CONTEXT_METRICS, 0.5))
        self.assertIsNone(scores[2]["faithfulness"])
        self.assertEqual(summary["context_recall"], {"scored": 3, "eligible": 3, "mean": 0.5})
        self.assertEqual(summary["answer_relevancy"], {"scored": 1, "eligible": 2, "mean": 1})

    def test_external_evaluator_is_rejected_before_model_initialization(self):
        with patch.dict(os.environ, {"RAGAS_EXTERNAL_INFERENCE": "1"}):
            with self.assertRaisesRegex(ValueError, "External Ragas inference is disabled"):
                build_local_models()
