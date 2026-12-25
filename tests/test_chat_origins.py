from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        ("http://127.0.0.1:3001", True),
        ("http://localhost:3001", True),
        ("http://localhost:3000", False),
        ("https://example.org", False),
        ("null", False),
    ],
)
def test_chat_origin_preflight_and_response(monkeypatch, origin, allowed):
    monkeypatch.setenv("WEB_PORT", "3001")
    check = AsyncMock(return_value=True)
    with TestClient(create_app((check, check))) as client:
        path = "/api/v1/chat/stream"
        headers = {"Origin": origin}
        preflight = client.options(
            path,
            headers={
                **headers,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == (200 if allowed else 400)
        invalid = client.post(path, headers=headers, json={"prompt": ""})
        assert invalid.status_code == 422
        for response in (preflight, invalid):
            assert response.headers.get("access-control-allow-origin") == (
                origin if allowed else None
            )
            assert "access-control-allow-credentials" not in response.headers
