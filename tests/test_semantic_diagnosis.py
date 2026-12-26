"""Check the live diagnostic path without grading real model output in unit tests."""

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from app.dialogue import Route, numbers
from app.generation import Evidence, GroundedAnswerGenerator
from app.inference.conversation import ConversationalModel, request_language
from app.prompts.conversation import COMPLETE, SUPPORT
from app.schemas.chat import WorkerRequest
from app.services.guidance import service_reply
from app.services.orchestrator import select_tool


@pytest.mark.parametrize(
    "question,claim,source",
    [
        (
            "Que faire si le signal est faible ?",
            "Le téléphone doit se reconnecter au réseau.",
            "Reconnect to the network.",
        ),
        ("How do I restore connectivity?", "Rejoin the mobile network.", "Reconnect the phone."),
        ("¿Qué hago ahora?", "Vuelva a conectarse a la red.", "Rejoin the network."),
        ("Que faire ensuite ?", "Patientez avant une nouvelle tentative.", "Wait before retrying."),
    ],
)
def test_semantic_support_and_completeness_are_independent_of_wording(question, claim, source):
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(side_effect=[("YES", 1, 1), ("COMPLETE", 1, 1)])
    e = Evidence("C4", "id", "30101", "url", "Title", "Section", source)
    answer = f"30101 — {claim[:-1]} [C4]."
    result = GroundedAnswerGenerator(model).validate(question, [e], answer)
    assert result.answer == answer
    entailment, completeness = model.complete.call_args_list
    assert entailment.args[2] == SUPPORT and completeness.args[2] == COMPLETE
    assert json.loads(entailment.args[0])["evidence"][0]["text"] == source
    assert json.loads(completeness.args[0])["answer"] == answer


@pytest.mark.parametrize("vote,finish", [("YES", "length"), ("YES and NO", "stop"), ("NO", "stop")])
def test_inconclusive_source_check_never_publishes_a_claim(vote, finish):
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = finish
    model.complete = Mock(return_value=(vote, 1, 1))
    e = Evidence("C1", "id", "30101", "url", "Title", "Section", "An incident occurred.")
    result = GroundedAnswerGenerator(model).validate(
        "Que vérifier ?", [e], "Vérifiez le téléphone [C1]."
    )
    assert result.abstention_reason == "unsupported_claim" and not result.citations
    model.complete.assert_called_once()


def test_grounded_quantity_classification_keeps_unrelated_identifiers():
    assert numbers("500 envois, erreur 30005", ["500 envois"])[0] == ["30005"]
    assert numbers("30005 ou 30006", ["30005 ou 30006", "30006"])[0] == ["30005", "30006"]
    assert numbers("30005", ["500 envois"])[0] == ["30005"]


def test_semantics_come_from_the_plan_for_an_unfamiliar_formulation():
    model = Mock(last_finish_reason="stop")
    req = WorkerRequest(prompt="Welche Fehler hängen mit der Warteschlange zusammen?")
    model.complete.return_value = (
        json.dumps(dict(tool="catalogue", category="capacite", category_span="Warteschlange")),
        1,
        1,
    )
    assert select_tool(req, model)[1].category == "capacite"
    model.complete.return_value = (
        json.dumps(dict(tool="catalogue", category="capacite", category_span="absent")),
        1,
        1,
    )
    assert select_tool(req, model)[1].category is None


def test_clarification_receives_service_metadata_and_no_incident_text():
    model = Mock(last_finish_reason="stop")
    model.complete.side_effect = [("Pouvez-vous préciser votre demande ?", 1, 1), ("YES", 1, 1)]
    req = WorkerRequest(prompt="Une question privée sur le réseau")
    result = service_reply(req, Route(tool="clarify", reason="unclear"), model, language="fr")
    assert result
    for call in model.complete.call_args_list:
        assert req.prompt not in call.args[0]
        assert call.kwargs.get("emit") is None
    assert json.loads(model.complete.call_args_list[0].args[0])["language"] == "fr"


def test_detect_request_language_without_search_query_or_passages():
    detector = SimpleNamespace(
        DetectorFactory=SimpleNamespace(seed=None),
        detect=Mock(return_value="fr"),
        LangDetectException=ValueError,
    )
    with patch.dict("sys.modules", {"langdetect": detector}):
        prompt = "Que dois-je faire ?"
        assert request_language(prompt) == "fr"
        detector.detect.assert_called_once_with(prompt)
        detector.detect.side_effect = ValueError
        assert request_language("???") == "en"


def test_english_is_default_when_language_detection_is_unavailable():
    with patch.dict("sys.modules", {"langdetect": None}):
        assert request_language("30003") == "en"
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=('{"claims":[]}', 1, 1))
    item = Evidence("C1", "id", "30101", "url", "Title", "Description", "A message failed.")
    model.generate_with_timings("What happened?", [item])
    assert model.language == "en"
    assert "English" in model.complete.call_args.args[2]


@pytest.mark.parametrize("language,start", [("en", "I can’t"), ("fr", "Je ne"), ("", "I can’t")])
def test_localized_refusals_use_approved_text_only(language, start):
    from pydantic import ValidationError

    from app.schemas.chat import Answer, tool_result

    service = tool_result(Route(tool="clarify", reason="unclear"), 0, language=language)
    diagnostic = GroundedAnswerGenerator(SimpleNamespace(language=language)).answer("?", [])
    assert service.answer.startswith(start)
    assert diagnostic.answer == service.answer
    with pytest.raises(ValidationError, match="Invalid abstention"):
        Answer.model_validate({**service.model_dump(), "answer": "Unverified explanation."})


@pytest.mark.parametrize(
    "label,finish,expected",
    [
        ("COMPLETE", "stop", True),
        ("COMPLETE", "length", False),
        ("PARTIAL", "stop", False),
        ("YES", "stop", False),
        ("COMPLETE or PARTIAL", "stop", False),
    ],
)
def test_coverage_uses_a_distinct_verdict_from_support(label, finish, expected):
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = finish
    model.complete = Mock(return_value=(label, 1, 1))
    assert model.complete_answer("Is this certain?", "No, it is only a possibility.") is expected


def test_clipped_sentence_points_to_the_neighbor_with_the_complete_text():
    from app.inference.conversation import passage_text

    first = Evidence("C1", "id1", "30101", "url", "Title", "Body", "First sentence. Next step")
    second = Evidence(
        "C2", "id2", "30101", "url", "Title", "Body", "ence. Next step is to wait.", offset=10
    )
    assert passage_text(first, [first, second]) == "First sentence."
    assert passage_text(second, [first, second]) == second.content
    assert passage_text(first, [first]) == first.content
    assert first.content.endswith("Next step")


def test_retry_only_sees_supported_claims_and_still_requires_complete_coverage():
    from app.services.rag_engine import generate

    a = Evidence("C1", "id1", "30101", "url", "Title", "Body", "A is pending.")
    b = Evidence("C2", "id2", "30102", "url", "Title", "Body", "B is complete.")
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(
        side_effect=[
            (
                '{"claims":[{"source":"C1","phrase":"A is pending."},{"source":"C2","phrase":"B was rejected."}]}',
                1,
                1,
            ),
            ("YES", 1, 1),
            ("NO", 1, 1),
            (
                '{"claims":[{"source":"C1","phrase":"A is pending."},{"source":"C2","phrase":"B is complete."}]}',
                1,
                1,
            ),
            ("YES", 1, 1),
            ("YES", 1, 1),
            ("PARTIAL", 1, 1),
        ]
    )
    result, *_ = generate("Compare 30101 and 30102.", [a, b], model, True)
    retry = json.loads(model.complete.call_args_list[3].args[0])["previous_validation_error"]
    assert retry["missing_codes"] == ["30102"]
    assert "A is pending" in retry["supported_draft"] and "rejected" not in str(retry)
    assert result.abstention_reason == "incomplete_answer"
    assert not result.citations
