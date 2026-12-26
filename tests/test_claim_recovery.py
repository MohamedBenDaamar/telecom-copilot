import json
from unittest.mock import Mock

import pytest

from app.catalogue import verified_passages
from app.generation import Evidence, GroundedAnswerGenerator
from app.inference.conversation import ConversationalModel
from app.services.rag_engine import generate


def passage(code, section, marker):
    key, row = next(
        (key, row)
        for key, row in verified_passages().items()
        if row["code"] == code and row["section"] == section and row["offset"] == 0
    )
    return Evidence.from_hit(dict(id=key, payload=row), marker)


@pytest.fixture
def model():
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    return model


def test_delivery_failure_keeps_verified_explanation_and_discards_spam_attribution(model):
    evidence = [passage("30007", "Description", 1), passage("30007", "Possible causes", 2)]
    model.complete = Mock(
        side_effect=[
            (
                '{"claims":[{"source":"C1","phrase":"Twilio ou l’opérateur a filtré le SMS."},'
                '{"source":"C2","phrase":"Twilio a identifié votre SMS comme du spam."}]}',
                1,
                2,
            ),
            ("YES", 1, 2),
            ("NO", 1, 2),
            ("COMPLETE", 1, 2),
        ]
    )
    question = "Un SMS n’a pas été livré et Twilio affiche le code 30007. Que s’est-il passé ?"
    result, *_ = generate(question, evidence, model, True)
    assert result.status == "answered"
    assert result.answer == "30007 — Twilio ou l’opérateur a filtré le SMS [C1]."
    assert [c["citation_id"] for c in result.citations] == ["C1"]
    review = json.loads(model.complete.call_args.args[0])
    assert "spam" not in review["answer"]
    assert review["answer"] == result.answer
    assert [e["text"] for e in review["evidence"]] == [e.content for e in evidence]
    assert "Twilio a identifié votre SMS" not in json.dumps(review, ensure_ascii=False)


def test_rejected_check_cannot_supply_a_requested_action(model):
    evidence = [passage("30005", "Description", 1), passage("30005", "Possible solutions", 2)]
    model.supports = Mock(side_effect=[True, False])
    model.complete = Mock(return_value=("NO", 1, 2))
    result = GroundedAnswerGenerator(model).validate(
        "Que signifie 30005 et que vérifier ?",
        evidence,
        "30005 — Le numéro est inconnu [C1]. Vérifiez le mot de passe [C2].",
    )
    assert result.abstention_reason == "incomplete_answer"
    assert not result.citations
    assert "mot de passe" not in model.complete.call_args.args[0]


@pytest.mark.parametrize("finish, verdict", [("stop", "NO"), ("length", "YES")])
def test_incomplete_or_unconfirmed_remainder_is_withheld(model, finish, verdict):
    evidence = [passage("30007", "Description", 1)]
    model.supports = Mock(side_effect=[True, False])
    model.last_finish_reason = finish
    model.complete = Mock(return_value=(verdict, 1, 2))
    result = GroundedAnswerGenerator(model).validate(
        "Que signifie 30007 et qui a bloqué le SMS ?",
        evidence,
        "30007 — Le SMS a été filtré [C1]. Twilio a bloqué ce SMS [C1].",
    )
    assert result.status == "abstained" and not result.citations
    model.complete.assert_called_once()


def test_removing_a_required_code_cannot_leave_a_one_sided_comparison(model):
    evidence = [passage("30003", "Description", 1), passage("30007", "Description", 2)]
    model.supports = Mock(side_effect=[False, True])
    model.complete = Mock(return_value=("YES", 1, 2))
    result = GroundedAnswerGenerator(model).validate(
        "Quelle différence entre 30003 et 30007 ?",
        evidence,
        "30003 — Le compte est suspendu [C1]. 30007 — Le SMS a été filtré [C2].",
    )
    assert result.status == "abstained" and not result.citations
    model.complete.assert_not_called()


def test_recovery_keeps_later_sentences_and_original_source_numbers(model):
    evidence = [passage("30005", "Description", 1), passage("30005", "Possible solutions", 2)]
    model.supports = Mock(side_effect=[False, True, False, True])
    model.complete = Mock(return_value=("COMPLETE", 1, 2))
    result = GroundedAnswerGenerator(model).validate(
        "Que vérifier pour 30005 ?",
        evidence,
        "30005 — Le compte est suspendu [C1]. 30005 — Vérifiez le format E.164 [C2]. "
        "Le numéro est résilié [C1]. Vérifiez aussi l’indicatif du pays [C2].",
    )
    assert result.answer == (
        "30005 — Vérifiez le format E.164 [C2].\nVérifiez aussi l’indicatif du pays [C2]."
    )
    assert [c["citation_id"] for c in result.citations] == ["C2"]


@pytest.mark.parametrize(
    "extra, reason",
    [
        ("Un ajout sans source.", "uncited_sentence"),
        ("Une citation inconnue [C9].", "unknown_citation:C9"),
        ("30007 — Le SMS est filtré [C2].", "wrong_citation_mapping"),
    ],
)
def test_broken_citations_still_reject_the_whole_draft(model, extra, reason):
    evidence = [passage("30007", "Description", 1), passage("30003", "Description", 2)]
    model.supports = Mock(return_value=True)
    model.complete = Mock(return_value=("YES", 1, 2))
    result = GroundedAnswerGenerator(model).validate(
        "Que signifie 30007 ?", evidence, "30007 — Le SMS a été filtré [C1]. " + extra
    )
    assert result.abstention_reason == reason and not result.citations
    model.complete.assert_not_called()
