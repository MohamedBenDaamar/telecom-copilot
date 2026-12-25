"""Exercise the real ASGI lifespan, SQL statements and SSE boundary without a network."""

import asyncio
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

import httpx
import pytest
from sqlalchemy.dialects import postgresql

from app.api.routes import chat
from app.schemas.chat import ABSTENTION, Answer, ChatRequest
from app.repositories.history import metadata
from app.main import create_app

pytestmark = pytest.mark.asyncio


def abstention(retrieved):
    return Answer(
        status="abstained",
        answer=ABSTENTION,
        citations=[],
        abstention_reason="insufficient_relevance",
        retrieved=retrieved,
        retrieval_ms=1,
        raw_first_token_ms=None,
        generation_ms=0,
        validation_ms=1,
    )


async def test_lifespan_and_history_round_trip(monkeypatch):
    for variable in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
        monkeypatch.setenv(variable, "fixture")
    engine = MagicMock()
    conn = AsyncMock()
    engine.begin.return_value.__aenter__.return_value = conn
    engine.connect.return_value.__aenter__.return_value = conn
    engine.dispose = AsyncMock()
    conn.scalar.return_value = 1
    qdrant = AsyncMock()
    qdrant.get.return_value = httpx.Response(200)
    context = MagicMock()
    context.__aenter__.return_value = qdrant
    api = create_app()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url="http://test")
    async with client:
        with (
            patch("app.storage.create_async_engine", return_value=engine),
            patch("app.storage.httpx.AsyncClient", return_value=context),
        ):
            async with api.router.lifespan_context(api):
                conn.run_sync.assert_awaited_once_with(metadata.create_all)
                assert (await client.get("/ready")).status_code == 200
                qdrant.get.assert_awaited_once_with("/readyz")
                request = ChatRequest(prompt="Météo ?", filters={"code": "30003"}, top_k=2)
                result = abstention(2)
                rid = uuid4()
                await api.state.history.save(rid, request, result)
                insert = conn.execute.await_args.args[0].compile(dialect=postgresql.dialect())
                assert insert.isinsert
                assert insert.params == {
                    "request_id": rid,
                    "session_id": request.session_id,
                    "prompt": request.prompt,
                    "parameters": {"filters": {"category": None, "code": "30003"}, "top_k": 2},
                    "result": result.model_dump(mode="json"),
                }
                rows = Mock()
                rows.mappings.return_value = [
                    dict(insert.params, sequence=1, created_at=datetime.now(timezone.utc))
                ]
                conn.execute.return_value = rows
                response = await client.get(f"/api/v1/sessions/{request.session_id}/history")
                assert response.status_code == 200
                assert response.json()[0]["result"] == result.model_dump(mode="json")
                select = conn.execute.await_args.args[0].compile(dialect=postgresql.dialect())
                assert "WHERE chat_turns.session_id =" in str(select)
                assert list(select.params.values()) == [request.session_id]
                assert "ORDER BY chat_turns.sequence" in str(select)
    engine.dispose.assert_awaited_once()
    context.__aexit__.assert_awaited_once()


async def test_cancelling_sse_before_validation_closes_worker_without_saving():
    waiting = asyncio.Event()

    async def stalled():
        waiting.set()
        await asyncio.Future()

    reader = Mock(readline=stalled)
    writer = Mock(drain=AsyncMock())
    api = create_app()
    api.state.history = AsyncMock()
    api.state.checks = (AsyncMock(return_value=True), AsyncMock())
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        response = await chat.chat_stream(ChatRequest(prompt="30003 ?"), SimpleNamespace(app=api))
        stream = response.body_iterator
        status = await anext(stream)
        assert status.event == "status" and json.loads(status.data)["phase"] == "preparing"
        task = asyncio.create_task(anext(stream))
        await asyncio.wait_for(waiting.wait(), 1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    writer.close.assert_called_once()
    api.state.history.save.assert_not_awaited()


async def test_all_limits_through_asgi_and_worker_boundary():
    check = AsyncMock(return_value=False)
    api = create_app((check, AsyncMock()))
    api.state.history = AsyncMock()
    async with (
        api.router.lifespan_context(api),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url="http://test") as client,
    ):
        with patch("app.api.routes.chat.connect_worker") as connect:
            path = "/api/v1/chat/stream"
            assert (await client.post(path, json={"prompt": "SMS"})).status_code == 500
            connect.assert_not_awaited()
            api.state.history.save.assert_not_awaited()
            check.return_value = True
            for limit in range(22):
                reader = asyncio.StreamReader()
                writer = Mock(drain=AsyncMock())
                connect.return_value = reader, writer
                if 1 <= limit <= 20:
                    reader.feed_data(abstention(limit).model_dump_json().encode() + b"\n")
                reader.feed_eof()
                response = await client.post(path, json={"prompt": "SMS", "top_k": limit})
                if limit in (0, 21):
                    assert response.status_code == 422
                    writer.write.assert_not_called()
                    continue
                assert response.status_code == 200
                assert json.loads(writer.write.call_args.args[0])["chat"]["top_k"] == limit
                names = [
                    line[7:] for line in response.text.splitlines() if line.startswith("event: ")
                ]
                assert names[:2] == ["status", "sources"]
                assert names[-1] == "done" and set(names[2:-1]) == {"token"}
                assert api.state.history.save.await_args.args[2] == abstention(limit)
            assert check.await_count == 21
            assert connect.await_count == api.state.history.save.await_count == 20


async def test_incremental_tokens_precede_result_and_rejected_draft_is_retracted():
    reader = Mock(readline=AsyncMock())
    writer = Mock(drain=AsyncMock())
    api = create_app()
    api.state.history = AsyncMock()
    api.state.checks = (AsyncMock(return_value=True), AsyncMock())
    result = Answer(
        status="abstained",
        answer=ABSTENTION,
        citations=[],
        retrieved=0,
        abstention_reason="unsupported",
        retrieval_ms=2,
        generation_ms=3,
        raw_first_token_ms=1,
        validation_ms=1,
    )
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        response = await chat.chat_stream(ChatRequest(prompt="test"), SimpleNamespace(app=api))
        stream = response.body_iterator
        assert (await anext(stream)).event == "status"
        for piece in ["pro", "visional"]:
            reader.readline.return_value = b"delta " + json.dumps({"text": piece}).encode()
            frame = await anext(stream)
            assert frame.event == "token" and json.loads(frame.data) == dict(
                text=piece, provisional=True
            )
            api.state.history.save.assert_not_awaited()
        reader.readline.return_value = result.model_dump_json().encode()
        assert (await anext(stream)).event == "sources"
        correction = await anext(stream)
        assert (
            correction.event == "correction" and json.loads(correction.data)["text"] == ABSTENTION
        )
        assert (await anext(stream)).event == "done"
        assert api.state.history.save.await_args.args[-1] == result
        await stream.aclose()
