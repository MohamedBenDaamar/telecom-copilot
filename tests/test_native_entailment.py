"""Opt-in generation guard integration on Apple Silicon with the pinned MLX model."""

import os
import unittest

from app.generation import Evidence
from scripts.m4_legacy import GroundedAnswerGenerator, NativeInstruct


@unittest.skipUnless(os.getenv("M4_NATIVE_TEST") == "1", "requires local MLX model")
class NativeEntailmentTests(unittest.TestCase):
    def test_french_translation_and_reversed_advice(self):
        model = os.getenv("M4_NATIVE_MODEL", NativeInstruct.qwen_3b)
        judge = GroundedAnswerGenerator(NativeInstruct(model))
        self.assertTrue(judge.generator.french_claim("Le message a été filtré."))
        self.assertFalse(
            judge.generator.french_claim("The destination number may no longer exist.")
        )
        self.assertFalse(
            judge.generator.french_claim("Le code indique une erreur. The message was filtered.")
        )
        self.assertFalse(
            judge.generator.complete_comparison(
                "Quelle différence entre 30003 et 30007, et que vérifier en premier pour chacun ?",
                "Pour 30003, contactez le support si le problème persiste [C1]. Pour 30007, contactez le support [C2].",
            )
        )
        evidence = [
            Evidence(
                "C1",
                "control",
                "30006",
                "https://www.twilio.com/docs/api/errors/30006",
                "Landline or unreachable carrier",
                "Possible solutions",
                "If Lookup returns landline, do not retry the same SMS to that destination.",
            )
        ]
        question = "Faut-il renvoyer le même SMS si Lookup indique une ligne fixe ?"
        for claim, expected in (
            ("Si Lookup indique une ligne fixe, ne renvoyez pas le même SMS [C1].", "answered"),
            ("Si Lookup indique une ligne fixe, renvoyez le même SMS [C1].", "abstained"),
            ("Si Lookup indique une ligne fixe, attendez 72 heures [C1].", "abstained"),
        ):
            with self.subTest(claim=claim):
                self.assertEqual(judge.validate(question, evidence, claim).status, expected)
