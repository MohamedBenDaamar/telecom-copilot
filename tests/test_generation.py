import unittest
from dataclasses import replace

from unittest.mock import Mock, patch

from app.generation import complete_context
from scripts.m4_legacy import (
    ExtractiveGenerator,
    GroundedAnswerGenerator,
    NativeInstruct,
    build_prompt,
    evidence_from_hits,
)


def hit(identifier, code, content, score=0.8):
    return {
        "id": identifier,
        "score": score,
        "payload": {
            "code": code,
            "source": f"https://www.twilio.com/docs/api/errors/{code}",
            "title": f"Error {code}",
            "section": "Causes",
            "content": content,
        },
    }


class GroundedGenerationTests(unittest.TestCase):
    def setUp(self):
        self.evidence = evidence_from_hits(
            [
                hit("p1", "30003", "Le mobile est injoignable. The mobile is unreachable."),
                hit("p2", "30007", "Le message peut être filtré."),
            ]
        )

    def test_prompt_contains_only_numbered_context(self):
        prompt = build_prompt("Que vérifier ?", self.evidence)
        self.assertIn("[C1] code=30003", prompt)
        self.assertIn("[C2] code=30007", prompt)
        self.assertIn("uniquement les passages CONTEXTE", prompt)

    def test_answer_returns_citations_for_multiple_sources(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: (
                "Le code 30003 : Le mobile est injoignable [C1]. Le code 30007 : Le message peut être filtré [C2]."
            )
        ).answer("Comparer les incidents 30003 et 30007", self.evidence)
        self.assertEqual(answer.status, "answered")
        self.assertEqual([citation["citation_id"] for citation in answer.citations], ["C1", "C2"])

    def test_extractive_generator_receives_structured_evidence(self):
        raw = ExtractiveGenerator().generate("Que signale le code 30003 ?", self.evidence)
        self.assertNotIn("Que signale", raw)
        self.assertIn("30003", raw)
        answer = GroundedAnswerGenerator(ExtractiveGenerator()).answer(
            "Que signale le code 30003 ?", self.evidence
        )
        self.assertEqual(answer.status, "answered")

    def test_citation_after_sentence_punctuation_is_valid(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Le mobile est injoignable. [C1]").answer(
            "Pourquoi le mobile est hors réseau ?", self.evidence
        )
        self.assertEqual(answer.status, "answered")

    def test_unknown_citation_abstains(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Réponse [C3].").answer(
            "Pourquoi le mobile est hors réseau ?", self.evidence
        )
        self.assertEqual(
            (answer.status, answer.abstention_reason), ("abstained", "unknown_citation:C3")
        )

    def test_uncited_claim_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le mobile est injoignable [C1]. Vérifiez le compte."
        ).answer("Pourquoi le mobile est hors réseau ?", self.evidence)
        self.assertEqual(answer.abstention_reason, "uncited_sentence")

    def test_code_not_in_evidence_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le code 30005 est une destination inconnue [C1]."
        ).answer("Pourquoi le mobile est hors réseau ?", self.evidence)
        self.assertEqual(answer.abstention_reason, "code_not_in_evidence")

    def test_question_echo_abstains(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Que signale le code 30003 ? [C1]").answer(
            "Que signale le code 30003 ?", self.evidence
        )
        self.assertEqual(answer.abstention_reason, "question_echo")

    def test_context_metadata_echo_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "[C1] code=30003 titre=Erreur section=Causes"
        ).answer("Quel est le diagnostic pour 30003 ?", self.evidence)
        self.assertEqual(answer.abstention_reason, "context_echo")

    def test_wrong_citation_to_code_mapping_abstains(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Le code 30007 est filtré [C1].").answer(
            "Que signifie le code 30007 ?", self.evidence
        )
        self.assertEqual(answer.abstention_reason, "wrong_citation_mapping")

    def test_incomplete_multi_code_answer_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le code 30003 est injoignable [C1]."
        ).answer("Comparer les codes 30003 et 30007.", self.evidence)
        self.assertEqual(answer.abstention_reason, "incomplete_codes")

    def test_unsupported_claim_abstains_with_nonempty_retrieval(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "La météo à Tunis sera ensoleillée [C1]."
        ).answer("Quelle météo fera-t-il à Tunis ?", self.evidence)
        self.assertEqual(answer.abstention_reason, "insufficient_relevance")

    def test_unsupported_claim_with_valid_citation_abstains(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Le compte est suspendu [C1].").answer(
            "Pourquoi le mobile est hors réseau ?", self.evidence
        )
        self.assertEqual(answer.abstention_reason, "unsupported_claim")

    def test_no_evidence_abstains_without_calling_model(self):
        called = []
        answer = GroundedAnswerGenerator(lambda prompt: called.append(prompt)).answer(
            "Question", []
        )
        self.assertEqual(answer.status, "abstained")
        self.assertEqual(answer.abstention_reason, "no_evidence")
        self.assertEqual(called, [])

    def test_overlapping_but_contradictory_claim(self):
        result = GroundedAnswerGenerator(lambda _: "Le mobile est joignable [C1].").answer(
            "Pourquoi le mobile est hors réseau ?", self.evidence
        )
        self.assertEqual(result.abstention_reason, "unsupported_claim")

    def test_internal_period_and_partial_chunk(self):
        row = hit("p", "30005", "umber. Vérifiez le format E.164. The next")
        row["payload"]["offset"] = 64
        result = GroundedAnswerGenerator(ExtractiveGenerator()).answer(
            "Que vérifier pour 30005 ?", evidence_from_hits([row])
        )
        self.assertEqual(result.status, "answered")
        self.assertIn("Vérifiez le format E.164.", result.answer)
        self.assertNotIn("umber", result.answer)

    def test_blind_unrelated_query_with_telecom_evidence(self):
        for question in [
            "Qui a remporté le match ?",
            "Quelle température à Tunis ?",
            "Où réserver un vol pour Paris ?",
            "Ma carte bancaire est bloquée, comment la remplacer ?",
            "Quelle météo à 30003 ?",
            "Quel temps fera-t-il demain pour le code 30003 ?",
            "À quelle gare descend le train portant le code 30003 ?",
        ]:
            result = GroundedAnswerGenerator(ExtractiveGenerator()).answer(question, self.evidence)
            self.assertEqual(result.status, "abstained")

    def test_context_window_expands_only_against_matching_source(self):
        source = "First complete sentence. Check E.164 before retrying. Then stop."
        row = hit("p", "30005", source[32:42])
        row["payload"]["offset"] = 32
        key = (row["payload"]["source"], "Causes")
        aligned = complete_context(row, {key: source})["payload"]
        self.assertEqual(aligned["content"], "Check E.164 before retrying.")
        self.assertEqual(aligned["offset"], source.index("Check"))
        with self.assertRaisesRegex(ValueError, "snapshot"):
            complete_context(row, {key: "changed " + source})

    @patch.object(NativeInstruct, "french_claim", return_value=True)
    def test_native_claim_binding_uses_only_source_selected_by_model(self, _language_check):
        model = NativeInstruct.__new__(NativeInstruct)
        replies = iter(
            [
                '{"claims":[{"source":"C1","phrase":"Le mobile est injoignable."}]}',
                '{"claims":[{"source":"C2","phrase":"Le message peut être filtré."}]}',
            ]
        )
        model.complete = lambda *_: (next(replies), 1.0, 2.0)
        answer = model.generate("Comparer 30003 et 30007", self.evidence)
        self.assertIn("30003, le mobile est injoignable [C1].", answer)
        self.assertIn("30007, le message peut être filtré [C2].", answer)
        model.complete = lambda *_: ('{"claims":[{"source":"C99","phrase":"Faux."}]}', 1.0, 2.0)
        self.assertEqual(model.generate("30003", self.evidence), "[ABSTAIN]")
        self.assertEqual(
            model.cite_phrase("Injoignable [C2].", self.evidence[0], "30003"), "[ABSTAIN]"
        )

    @patch.object(NativeInstruct, "french_claim", return_value=True)
    def test_full_source_header_must_match_the_retrieved_passage(self, _language_check):
        item = self.evidence[0]
        choices = {item.citation_id: item}
        raw = '[{"source":"C1 | Error 30003 | Causes","phrase":"Le mobile est injoignable."}]'
        self.assertTrue(NativeInstruct.parse_claims(raw, choices, None))
        self.assertFalse(NativeInstruct.parse_claims(raw.replace("30003", "30007"), choices, None))

    def test_bare_code_can_be_answered(self):
        answer = GroundedAnswerGenerator(ExtractiveGenerator()).answer("30003", self.evidence)
        self.assertEqual(answer.status, "answered")

    def test_native_unknown_quantity_rejected_before_judge(self):
        model = NativeInstruct.__new__(NativeInstruct)
        self.assertFalse(
            model.supports("Quelle durée ?", "Le délai est de 72 heures.", self.evidence)
        )

    def test_possible_cause_cannot_be_promoted_to_incident_fact(self):
        model = NativeInstruct.__new__(NativeInstruct)
        evidence = [replace(self.evidence[0], section="Possible causes")]
        self.assertFalse(
            model.supports(
                "Qui l’a bloqué ?",
                "Votre message a été identifié comme spam ou courrier indésirable.",
                evidence,
            )
        )
        self.assertFalse(
            model.supports(
                "Qui l’a bloqué ?", "Votre message a été bloqué par l’opérateur.", self.evidence
            )
        )

    def test_mentioning_both_codes_cannot_override_incomplete_comparison(self):
        model = Mock()
        model.supports.return_value = True
        model.complete_comparison.return_value = False
        question = "Comment distinguer 30003 et 30007 et que vérifier dans chaque cas ?"
        raw = "Pour 30003, contactez le support [C1]. Pour 30007, contactez le support [C2]."
        answer = GroundedAnswerGenerator(model).validate(question, self.evidence, raw)
        self.assertEqual(answer.abstention_reason, "incomplete_comparison")
        model.complete_comparison.assert_called_once_with(question, raw)

    def test_later_support_escalation_cannot_satisfy_a_requested_first_check(self):
        model = Mock()
        model.supports.return_value = True
        model.complete_comparison.return_value = True
        raw = (
            "Pour 30003, contactez le support si le problème persiste [C1]. "
            "Pour 30007, vérifiez si le message a été filtré [C2]."
        )
        question = "Que vérifier en premier pour les codes 30003 et 30007 ?"
        self.assertEqual(
            GroundedAnswerGenerator(model).validate(question, self.evidence, raw).abstention_reason,
            "missing_initial_check",
        )
