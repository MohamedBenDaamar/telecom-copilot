from fastapi.testclient import TestClient
from app.main import create_app


def test_errors_do_not_reflect_input_or_internal_values():
    app = create_app(checks=())

    @app.get("/failure")
    async def fail():
        raise RuntimeError("private")

    with TestClient(app, raise_server_exceptions=False) as client:
        for res, code in [
            (client.get("/failure"), 500),
            (client.post("/api/v1/chat/stream", json={"prompt": {"private": True}}), 422),
        ]:
            assert res.status_code == res.json()["code"] == code
            assert "private" not in res.text


def test_simple_lookup_requires_a_model_plan_and_grounded_search():
    from unittest.mock import Mock
    from app.services.orchestrator import select_tool
    from app.schemas.chat import WorkerRequest

    model = Mock(last_finish_reason="stop")
    for prompt, tool, expected in [
        ("30003", "lookup", "diagnose"),
        ("30003 vs 30007", "lookup", "diagnose"),
        ("what r the diff codes err ?", "catalogue", "catalogue"),
        ("j e voudrere avoir tous les code erreur de twilio idiot", "catalogue", "catalogue"),
        ("non mate code rrr twilio", "catalogue", "catalogue"),
        ("444", "lookup", "clarify"),
    ]:
        model.complete.return_value = ('{"tool":"' + tool + '"}', 1, 2)
        _, route = select_tool(WorkerRequest(prompt=prompt), model)
        assert route.tool == expected
    assert model.complete.call_count == 6


def test_ordinals_and_topic_boundaries():
    from app.dialogue import Memory, resolve, Plan
    from app.schemas.chat import ChatRequest

    def turn(*codes):
        return Memory(prompt="?", codes=list(codes))

    def follow(history, ref, position=None):
        return resolve(
            ChatRequest(prompt="Et ?"),
            Plan(tool="lookup", reference=ref, position=position),
            history,
        )

    page = turn("30003", "30007", "30005")
    assert follow([page], "ordinal", 3).codes == ["30005"]
    assert follow([page], "ordinal", 4).reason == "ambiguous"
    history = [turn("30003", "30007"), turn("30007")]
    assert follow(history, "other").codes == ["30003"]
    assert follow(history, "all").codes == ["30003", "30007"]
    assert follow(history + [turn("30001")], "other").reason == "ambiguous"
    assert follow(history + [turn()], "second").reason == "ambiguous"


def test_service_generation_checks_scope_and_never_uses_a_canned_reply():
    from app.services.guidance import service_reply
    from app.dialogue import Route
    from app.schemas.chat import WorkerRequest
    from unittest.mock import Mock

    model = Mock(last_finish_reason="stop")
    route = Route(tool="clarify", missing=["444"], reason="unknown")
    chat = WorkerRequest(prompt="444?")
    model.complete.side_effect = [
        ("999", 1, 1),
        ("444 absent de cette sélection.", 2, 2),
        ("YES", 1, 1),
    ]
    assert service_reply(chat, route, model) == "444 absent de cette sélection."
    model.complete.side_effect = [("444 causes blocking", 1, 1), ("NO", 1, 1)] * 2
    assert service_reply(chat, route, model) is None


def test_generation_only_uses_passages_and_protects_verifier_tokens():
    from app.inference.conversation import ConversationalModel
    from unittest.mock import Mock

    m = object.__new__(ConversationalModel)
    m.emit = Mock()
    m.complete = Mock(return_value=("text", 0, 1))
    m.last_finish_reason = "stop"
    assert m.generate_with_timings("my question", [])[0] == "text"
    assert m.complete.call_args.kwargs["emit"] is m.emit
    m.last_finish_reason = "length"
    assert m.generate_with_timings("reformulate", [], repair_reason="incomplete")[0] == "[ABSTAIN]"
    assert m.complete.call_args.kwargs["emit"] is None


def test_scenario_manifest_is_distinct_from_human_references():
    from scripts.campaign_v2 import robustness

    cases = list(robustness())
    assert len(cases) == len(set(c["id"] for c in cases)) == 140
    assert len(set(tuple(c["turns"]) for c in cases)) == 140
    assert all(set(c) == {"id", "group", "turns"} for c in cases)
    assert sum(len(c["turns"]) for c in cases) == 180
