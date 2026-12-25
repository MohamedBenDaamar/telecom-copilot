import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.schemas.chat import ABSTENTION, Answer, ChatRequest
from app.main import create_app
from app.retrieval.hybrid import BM25
from app.retrieval.index import search
from scripts.chat_worker import retrieve, serve_client


def valid_answer():
    return dict(
        status="answered",
        answer="Le code 30003 indique un mobile injoignable [C1].",
        citations=[
            dict(
                citation_id="C1",
                passage_id=str(uuid4()),
                code="30003",
                source="https://www.twilio.com/docs/api/errors/30003",
                title="Unreachable handset",
                section="Description",
                content="The handset is unavailable.",
                score=0.75,
            )
        ],
        abstention_reason=None,
        retrieved=1,
        retrieval_ms=4,
        raw_first_token_ms=12,
        generation_ms=20,
        validation_ms=3,
    )


@pytest.fixture
def service():
    api = create_app((AsyncMock(return_value=True), AsyncMock(return_value=True)))
    api.state.history = AsyncMock()
    reader = AsyncMock()
    writer = Mock()
    writer.drain = AsyncMock()
    with (
        patch(
            "app.api.routes.chat.connect_worker",
            new_callable=AsyncMock,
            return_value=(reader, writer),
        ) as connect,
        TestClient(api) as client,
    ):
        yield client, reader, writer, api.state.history, connect


PATH = "/api/v1/chat/stream"


def parse(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = []
    for frame in response.text.split("\r\n\r\n"):
        if frame.startswith("event:"):
            name, data = frame.split("\r\n")
            events.append((name[7:], json.loads(data[6:])))
    return events


@pytest.mark.parametrize(
    "changes",
    [
        {"session_id": "bad"},
        {"prompt": "   "},
        {"prompt": "x" * 2001},
        {"top_k": 0},
        {"top_k": 21},
        {"top_k": 1.5},
        {"top_k": True},
        {"top_k": "5"},
        {"filters": {"category": "unknown"}},
        {"filters": {"code": "12345"}},
        {"filters": {"unexpected": 1}},
        {"answerable": True},
    ],
)
def test_invalid_request_never_starts_work(service, changes):
    client, _, _, store, connect = service
    assert client.post(PATH, json={"prompt": "test", **changes}).status_code == 422
    connect.assert_not_called()
    store.save.assert_not_called()


@pytest.mark.parametrize("top_k", [1, 20])
def test_stream_is_bound_to_session_and_persisted_once(service, top_k):
    client, reader, writer, store, _ = service
    result = valid_answer()
    reader.readline.side_effect = [b"generating\n", json.dumps(result).encode()]
    session = str(uuid4())
    events = parse(
        client.post(
            PATH,
            json={
                "session_id": session,
                "prompt": "  Question  ",
                "top_k": top_k,
                "filters": {"code": "30003"},
            },
        )
    )
    names = [name for name, _ in events]
    assert names[:3] == ["status", "status", "sources"]
    assert names[3:-1] and set(names[3:-1]) == {"token"} and names[-1] == "done"
    assert events[2][1]["sources"] == result["citations"]
    assert "".join(data["text"] for name, data in events if name == "token") == result["answer"]
    done = events[-1][1]
    assert done["session_id"] == session
    assert done["timing_ms"]["model_first_raw_token"] == 12
    assert (
        done["timing_ms"]["validated"]
        <= done["timing_ms"]["first_public_token"]
        <= done["timing_ms"]["total"]
    )
    store.save.assert_awaited_once()
    rid, chat, saved = store.save.await_args.args
    assert str(rid) == done["request_id"] and chat.prompt == "Question"
    assert saved == Answer(**result)
    assert json.loads(writer.write.call_args.args[0])["chat"]["top_k"] == top_k
    assert writer.close.called


@pytest.mark.parametrize(
    "fault", ["missing", "code", "url", "extra", "abstention", "too_many", "scope", "eof"]
)
def test_invalid_model_data_never_becomes_public(service, fault):
    client, reader, _, store, _ = service
    result = valid_answer()
    if fault == "missing":
        result["answer"] = "Secret proposal without citation."
    if fault == "code":
        result["answer"] = "Le code 30007 [C1]."
    if fault == "url":
        result["citations"][0]["source"] = "https://www.twilio.com/docs/api/errors/30007"
    if fault == "extra":
        result["raw_prediction"] = "Secret proposal"
    if fault == "abstention":
        result.update(status="abstained", citations=[], abstention_reason="unsupported_claim")
    if fault == "too_many":
        result["retrieved"] = 2
    reader.readline.return_value = b"" if fault == "eof" else json.dumps(result).encode()
    response = client.post(
        PATH,
        json={
            "prompt": "Test",
            "top_k": 1,
            "filters": {"code": "30007" if fault == "scope" else "30003"},
        },
    )
    assert [n for n, _ in parse(response)] == ["status", "error"]
    assert "Secret" not in response.text
    store.save.assert_not_awaited()


def test_pre_stream_failure_and_history_failure_are_sanitized(service):
    client, _, _, store, connect = service
    connect.side_effect = OSError("private")
    store.read.side_effect = RuntimeError("private")
    for response in (
        client.post(PATH, json={"prompt": "ok"}),
        client.get(f"/api/v1/sessions/{uuid4()}/history"),
    ):
        assert response.status_code == 500 and "private" not in response.text
    assert client.get("/api/v1/sessions/invalid/history").status_code == 422


def test_write_failure_never_emits_done(service):
    client, reader, _, store, _ = service
    reader.readline.return_value = json.dumps(valid_answer()).encode()
    store.save.side_effect = RuntimeError("private")
    response = client.post(PATH, json={"prompt": "ok"})
    names = [n for n, _ in parse(response)]
    assert names[-1] == "error" and "done" not in names and "private" not in response.text


def test_abstention_has_no_citations_and_allocates_uuid(service):
    client, reader, _, store, _ = service
    reader.readline.return_value = json.dumps(
        {
            **valid_answer(),
            "status": "abstained",
            "answer": ABSTENTION,
            "citations": [],
            "abstention_reason": "insufficient_relevance",
            "raw_first_token_ms": None,
        }
    ).encode()
    events = parse(client.post(PATH, json={"prompt": "Météo ?"}))
    assert events[1][1] == {"sources": []}
    assert UUID(events[0][1]["session_id"]) == store.save.await_args.args[1].session_id
    assert events[-1][1]["status"] == "abstained"
    assert (
        "text/event-stream"
        in client.get("/openapi.json").json()["paths"][PATH]["post"]["responses"]["200"]["content"]
    )


def test_filters_constrain_both_searches():
    points = [
        {
            "id": code,
            "payload": {
                "title": "Test",
                "code": code,
                "category": category,
                "content": "Test",
                "section": "Description",
            },
        }
        for code, category in [
            ("30003", "destination"),
            ("30005", "destination"),
            ("30007", "filtrage"),
        ]
    ]
    assert [h["id"] for h in BM25(points).search("Test", category="destination", code="30005")] == [
        "30005"
    ]
    with patch(
        "app.retrieval.index.api", new_callable=AsyncMock, return_value={"points": []}
    ) as call:
        asyncio.run(search(None, [], category="destination", code="30005"))
        assert call.await_args.args[-1]["filter"]["must"] == [
            {"key": "category", "match": {"value": "destination"}},
            {"key": "code", "match": {"value": "30005"}},
        ]


def test_disconnect_cancels_inflight_job_and_releases_slot():
    async def scenario():
        started = asyncio.Event()
        stopped = asyncio.Event()

        async def slow(*args):
            started.set()
            try:
                await asyncio.Future()
            finally:
                stopped.set()

        reader = asyncio.StreamReader()
        writer = Mock()
        slots = asyncio.Semaphore(1)
        reader.feed_data(
            json.dumps(
                {
                    "request_id": str(uuid4()),
                    "chat": ChatRequest(prompt="test").model_dump(mode="json"),
                }
            ).encode()
            + b"\n"
        )
        with patch("scripts.chat_worker.run_job", slow):
            task = asyncio.create_task(serve_client(reader, writer, slots))
            await asyncio.wait_for(started.wait(), 1)
            reader.feed_eof()
            await asyncio.wait_for(task, 1)
        assert stopped.is_set() and not slots.locked() and writer.close.called

    asyncio.run(scenario())


def test_comparison_balances_codes_and_prefers_section_openings():
    async def search_by_code(*args, code, category):
        assert category == "destination"
        return {
            "rrf": [
                {"payload": {"code": code, "section": section, "offset": offset}}
                for section in ("Possible solutions", "Description")
                for offset in (800, 0)
            ]
        }

    chat = ChatRequest(
        prompt="Quelle différence entre 30005 et 30003 et que vérifier ?",
        filters={"category": "destination"},
    )
    with patch("app.retrieval.hybrid.hybrid_search", search_by_code):
        hits = asyncio.run(retrieve(chat, None, [], None))
    payloads = [hit["payload"] for hit in hits]
    assert [p["code"] for p in payloads[:4]] == ["30005", "30003"] * 2
    assert [p["section"] for p in payloads[:4]] == ["Description"] * 2 + ["Possible solutions"] * 2
    assert [p["offset"] for p in payloads] == [0] * 4 + [800] * 4


def test_disconnect_while_waiting_does_not_launch_another_job():
    async def scenario():
        reader = asyncio.StreamReader()
        writer = Mock()
        reader.feed_data(
            json.dumps({"request_id": str(uuid4()), "chat": {"prompt": "Question"}}).encode()
            + b"\n"
        )
        reader.feed_eof()
        slots = asyncio.Semaphore(0)
        with patch("scripts.chat_worker.run_job", new_callable=AsyncMock) as run:
            await asyncio.wait_for(serve_client(reader, writer, slots), 1)
            slots.release()
            await asyncio.sleep(0)
            run.assert_not_called()
            assert writer.close.called

    asyncio.run(scenario())


def test_recorded_streams_match_restart_and_validation_boundaries():
    directory = Path(__file__).resolve().parents[1] / "docs/benchmarks"
    run = json.loads((directory / "m5_local.json").read_text())
    restart = json.loads((directory / "m5_restart.json").read_text())
    history = run["history"]
    assert restart["identical_history"] and restart["cancelled_history_empty"]
    assert restart["request_ids"] == [row["request_id"] for row in history]
    assert restart["passages"] == [
        c["passage_id"] for row in history for c in row["result"]["citations"]
    ]
    assert run["points"] == 239
    cancelled = run["cancelled"]
    rid = cancelled["frames"][0]["data"]["request_id"]
    assert cancelled["history"] == [] and rid not in restart["request_ids"]
    assert cancelled["worker"][-2] == f"{rid} disconnect"
    assert (
        cancelled["worker"][-1] == cancelled["worker"][0].replace("started", "stopped") + " exit=-9"
    )
    for index, case in enumerate([*run["parallel"], run["outside"]]):
        frames = case["frames"]
        done = frames[-1]["data"]
        row = next(r for r in history if r["request_id"] == done["request_id"])
        result = Answer.model_validate(row["result"])
        assert row["prompt"] == case["input"]["prompt"]
        assert row["session_id"] == done["session_id"] == case["input"]["session_id"]
        phases = {f["data"]["phase"]: f["ms"] for f in frames if f["event"] == "status"}
        names = [f["event"] for f in frames]
        assert names[: len(phases)] == ["status"] * len(phases)
        assert names[len(phases)] == "sources" and names[-1] == "done"
        assert set(names[len(phases) + 1 : -1]) == {"token"}
        assert frames[len(phases)]["data"]["sources"] == row["result"]["citations"]
        assert result.answer == "".join(f["data"]["text"] for f in frames if f["event"] == "token")
        timing = done["timing_ms"]
        assert timing["validated"] <= timing["first_public_token"] <= timing["total"]
        assert result.raw_first_token_ms == timing["model_first_raw_token"]
        if index < 2:
            assert phases["generating"] < run["health"]["at_ms"] < frames[len(phases)]["ms"]
            assert result.status == "answered" and result.raw_first_token_ms > 0
            assert {c.code for c in result.citations} == (
                {"30003"} if index == 0 else {"30003", "30007"}
            )
        else:
            assert result.status == "abstained" and result.raw_first_token_ms is None


def test_scoped_history_masking_and_concurrent_guard(service):
    from app.dialogue import Memory, Route
    from app.schemas.chat import tool_result

    client, reader, writer, store, connect = service
    sid = uuid4()
    active = client.app.state.active_sessions
    active.add(sid)
    path = f"/api/v1/sessions/{sid}"
    body = {"session_id": str(sid), "prompt": "test a@example.com"}
    assert client.post(PATH, json=body).status_code == 409
    assert client.delete(path).status_code == 409
    connect.assert_not_called()
    assert client.delete(f"/api/v1/sessions/{uuid4()}").status_code == 204
    active.remove(sid)
    store.recent.return_value = [Memory(prompt="30003", codes=["30003"])]
    reader.readline.side_effect = [
        b"planning\n",
        tool_result(Route(tool="help"), 4, "TelecomCopilot").model_dump_json().encode(),
    ]
    frames = parse(client.post(PATH, json=body))
    assert frames[-1][1]["status"] == "guidance"
    assert frames[-1][1]["timing_ms"]["planning"] == 4
    assert "@" not in frames[-1][1]["prompt"]
    data = json.loads(writer.write.call_args.args[0])["chat"]
    assert data["history"][0]["codes"] == ["30003"] and "@" not in data["prompt"]
    assert "@" not in store.save.await_args.args[1].prompt
    assert client.delete(path).status_code == 204
    assert not active
    store.remove.assert_awaited_with(sid)


def test_service_panel_distinguishes_worker_outage(service):
    client, _, _, _, _ = service
    with (
        patch("app.main.worker_ready", new=AsyncMock(return_value=False)),
        patch("app.retrieval.index.api", new=AsyncMock(return_value={"count": 239})),
    ):
        assert client.get("/api/v1/services").json() == {
            "status": "degraded",
            "postgres": True,
            "qdrant": True,
            "worker": False,
            "index": True,
        }
