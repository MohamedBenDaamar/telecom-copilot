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
