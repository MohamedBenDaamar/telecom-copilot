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
