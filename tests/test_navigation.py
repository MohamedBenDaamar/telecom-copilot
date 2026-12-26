"""Regression contracts for the routing layer. No network or native inference."""

from unittest.mock import Mock

import pytest

from app.schemas.chat import ChatRequest
from app.dialogue import Memory, Plan, numbers, plan_turn, resolve
from scripts.navigation_baseline import DESCRIPTIONS, navigation, operation_vectors
from app.catalogue import catalogue


@pytest.mark.parametrize(
    "prompt",
    [
        "Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?",
        "Compare 30005 vs 30006. Which checks should I do?",
        "Entre 30001 et 30035, quels contrôles ?",
    ],
)
def test_comparison_and_checks_cannot_become_quantities(prompt):
    plan = navigation(prompt, [], None)
    assert plan.tool == "diagnose" and plan.topic == "both"
    codes = numbers(prompt)[0]
    assert len(codes) == 2
    # Reproduce the erroneous annotation even if the fast path is disabled.
    plan.quantity_spans = codes
    route = resolve(ChatRequest(prompt=prompt), plan, [])
    assert route.tool == "diagnose" and route.codes == codes


def test_all_known_numbers_survive_a_false_quantity_prediction():
    for code in catalogue():
        route = resolve(
            ChatRequest(prompt=f"Explique {code}"), Plan(tool="lookup", quantity_spans=[code]), []
        )
        assert route.codes == [code]
        for prompt in [f"{code} SMS envoyés", f"volume estimé à {code}", f"{code} secondes"]:
            route = resolve(
                ChatRequest(prompt=prompt), Plan(tool="diagnose", quantity_spans=[prompt]), []
            )
            assert not route.codes and route.reason == "quantity"
    assert numbers("Un lot de 500 SMS, puis erreur 30003 et 30007", ["500 SMS"])[0] == [
        "30003",
        "30007",
    ]


def test_missing_optional_fields_do_not_erase_the_intent():
    model = Mock(last_finish_reason="stop")
    model.complete.return_value = (
        '{"tool":"catalogue","category":null,"reference":null,"topic":null,"query":null}',
        1,
        1,
    )
    assert plan_turn("Quels codes ?", [], model).tool == "catalogue"
    model.complete.assert_called_once()


def test_competing_operations_and_margin():
    class Embedded:
        def encode(self, texts, mode):
            assert mode == "query"
            if len(texts) == 1:
                return [[1.0, 0.0]]
            return [[1.0, 0.0] if t in DESCRIPTIONS["catalogue"] else [0.0, 1.0] for t in texts]

    encoder = Embedded()

    def load():
        return encoder

    assert navigation("Liste les codes", [], load).tool == "catalogue"
    assert (
        navigation("non, les codes Twilio", [Memory(prompt="les erreurs", codes=[])], load).tool
        == "catalogue"
    )
    ambiguous = Mock()
    ambiguous.encode.side_effect = lambda texts, mode: [[1.0, 0.0] for t in texts]
    assert navigation("Liste les codes", [], lambda: ambiguous) is None
    operation_vectors.cache_clear()


@pytest.mark.parametrize(
    "prompt",
    [
        "Liste des codes d'erreur HTTP",
        "Liste les erreurs de filtrage",
        "mon code erreur Twilio",
        "Je ne veux pas tous les codes",
        "500 messages, quelles erreurs ?",
        "Comment vérifier les erreurs ?",
        "Envoie un SMS pour les codes",
        "Compare 30003 et 30007 puis envoie le résultat",
        "Quelle différence entre 30003 SMS et 30007 SMS ?",
    ],
)
def test_uncertain_or_qualified_requests_stay_with_the_planner(prompt):
    assert navigation(prompt, [], None) is None
