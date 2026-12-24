import unittest

from app.generation import GroundedAnswerGenerator, build_prompt, evidence_from_hits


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
                hit("p1", "30003", "The destination handset is unreachable."),
                hit("p2", "30007", "The message was filtered by Twilio or a carrier."),
            ]
        )

    def test_prompt_contains_only_numbered_context(self):
        prompt = build_prompt("Que vérifier ?", self.evidence)
        self.assertIn("[C1] code=30003", prompt)
        self.assertIn("[C2] code=30007", prompt)
        self.assertIn("uniquement les passages CONTEXTE", prompt)

    def test_answer_returns_citations_for_multiple_sources(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le mobile est injoignable [C1]. Le message peut être filtré [C2]."
        ).answer("Comparer les incidents", self.evidence)
        self.assertEqual(answer.status, "answered")
        self.assertEqual([citation["citation_id"] for citation in answer.citations], ["C1", "C2"])

    def test_citation_after_sentence_punctuation_is_valid(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Le mobile est injoignable. [C1]").answer(
            "Question", self.evidence
        )
        self.assertEqual(answer.status, "answered")

    def test_unknown_citation_abstains(self):
        answer = GroundedAnswerGenerator(lambda prompt: "Réponse [C3].").answer(
            "Question", self.evidence
        )
        self.assertEqual(
            (answer.status, answer.abstention_reason), ("abstained", "unknown_citation:C3")
        )

    def test_uncited_claim_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le mobile est injoignable [C1]. Vérifiez le compte."
        ).answer("Question", self.evidence)
        self.assertEqual(answer.abstention_reason, "uncited_sentence")

    def test_code_not_in_evidence_abstains(self):
        answer = GroundedAnswerGenerator(
            lambda prompt: "Le code 30005 est une destination inconnue [C1]."
        ).answer("Question", self.evidence)
        self.assertEqual(answer.abstention_reason, "code_not_in_evidence")

    def test_no_evidence_abstains_without_calling_model(self):
        called = []
        answer = GroundedAnswerGenerator(lambda prompt: called.append(prompt)).answer(
            "Question", []
        )
        self.assertEqual(answer.status, "abstained")
        self.assertEqual(answer.abstention_reason, "no_evidence")
        self.assertEqual(called, [])
