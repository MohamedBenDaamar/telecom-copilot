"""The chat adaptation can choose evidence, but does not decide factual support."""

import json
from dataclasses import replace
from unittest.mock import Mock, patch

import pytest

from scripts.legacy_chat import ChatInstruct, focused_evidence
from app.generation import Evidence
from scripts.m4_legacy import GroundedAnswerGenerator, NativeInstruct
from scripts.m4_grounded_eval import answer_trace


def item(n, code, section, text):
    return Evidence(f"C{n}", str(n), code, "url", code, section, text)


def test_focus_uses_original_markers_and_preserves_full_text():
    description = item(3, "30101", "Description", "Delivery failed. This may be transient.")
    action = item(5, "30101", "Possible solutions", "Retry later.\nVerify the number.")
    cause = item(1, "30101", "Possible causes", "The destination cannot receive SMS.")
    escalation = replace(action, citation_id="C2", offset=389, content="Contact support.")
    evidence = [cause, description, action, escalation]
    focus = focused_evidence("Que signifie 30101 et que vérifier ?", evidence)
    assert [e.citation_id for e in focus] == ["C3", "C5"]
    assert [e.content for e in focus] == ["Delivery failed.", "Verify the number."]
    assert description.content.endswith("This may be transient.")
    assert all(e.content in evidence[i].content for i, e in enumerate(focus, 1))
    assert focused_evidence("Que vérifier après des échecs répétés 30101 ?", evidence) is evidence
    assert focused_evidence("Que vérifier sur le code 30102 ?", evidence) is evidence
    assert focused_evidence("Comment identifier une ligne fixe ?", evidence) is evidence


def test_conditional_steps_are_not_split_off():
    action = item(
        1, "30101", "Possible solutions", "If the issue persists:\nContact support.\nCheck logs."
    )
    assert focused_evidence("Que vérifier pour 30101 ?", [action]) == [action]


@pytest.mark.parametrize("verb", ["fonctionnez", "fonctionners"])
def test_language_correction_precedes_the_unchanged_support_check(verb):
    citation = item(1, "30101", "Description", "Service might not work.")
    phrase = ChatInstruct.cite_phrase(f"Le service pourrait ne pas {verb}.", citation, "30101")
    assert "pourrait ne pas fonctionner" in phrase
    model = ChatInstruct.__new__(ChatInstruct)
    model.complete = Mock(return_value=("NO", 1, 2))
    model.last_finish_reason = "stop"
    result = GroundedAnswerGenerator(model).validate("Que signifie 30101 ?", [citation], phrase)
    assert result.abstention_reason == "unsupported_claim"
    assert "pourrait ne pas fonctionner" in model.complete.call_args.args[0]


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("swap", "wrong_citation_mapping"),
        ("missing", "incomplete_codes"),
        ("untrusted", "generator_abstained"),
        ("truncated", "generator_abstained"),
        ("support", "unsupported_claim"),
        ("comparison", "incomplete_comparison"),
    ],
)
def test_joint_claims_cannot_evade_grounding(fault, reason):
    question = "Comment distinguer les codes 30101 et 30102 ?"
    items = [
        item(i, c, s, "Test.")
        for i, (c, s) in enumerate(
            [
                ("30101", "Description"),
                ("30102", "Description"),
                ("30101", "Possible solutions"),
                ("30102", "Possible solutions"),
            ],
            1,
        )
    ]
    claims = [
        {"source": "C1", "phrase": "Le code 30101 indique une erreur."},
        {"source": "C2", "phrase": "Le code 30102 indique un rejet."},
    ]
    if fault == "missing":
        claims.pop()
    if fault == "swap":
        claims[0]["source"] = "C2"
    if fault == "untrusted":
        claims[0]["source"] = "C9"
    model = ChatInstruct.__new__(ChatInstruct)
    model.complete = Mock(return_value=(json.dumps(claims), 2, 4))
    model.last_finish_reason = "length" if fault == "truncated" else "stop"
    model.supports = Mock(return_value=fault != "support")
    model.complete_comparison = Mock(return_value=fault != "comparison")
    with patch.object(NativeInstruct, "french_claim", return_value=True):
        row = answer_trace(
            "isolated", question, items, model, GroundedAnswerGenerator(model), repair=True
        )
    assert row["status"] == "abstained" and not row["citations"]
    assert row["abstention_reason"] == reason
    assert len(row["attempts"]) == 1
    if fault == "comparison":
        model.complete_comparison.assert_called_once()


def test_historical_chat_inherits_both_native_judges():
    assert ChatInstruct.supports is NativeInstruct.supports
    assert ChatInstruct.complete_comparison is NativeInstruct.complete_comparison
