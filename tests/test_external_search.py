import json
from datetime import date
from unittest.mock import AsyncMock, Mock
from urllib.parse import parse_qs
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import web
from app.main import create_app
from app.services.web import Summary, WebResult, WebTask, public_query, search, summarize
from scripts import chat_worker

QUESTION = "Quelle météo fera-t-il demain à Tunis ?"
ENTRY = dict(url="https://example.org/weather", title="Tunis", content="Demain, ciel couvert.")
TASK = WebTask(question=QUESTION, today=date(2026, 12, 25), snippets=[ENTRY["content"]])
VALID = '{"answer":"Ciel couvert.","sources":[1]}'


@pytest.mark.parametrize(
    "text",
    [
        "test@example.org",
        "tel +216 12 345 678",
        "⟨masqué⟩",
        "code 30007",
        "mon OTP",
        "https://example.org",
        "auth token",
    ],
)
def test_refuse_private_or_sms_queries(text):
    assert not public_query(text)


@pytest.mark.asyncio
async def test_search_excludes_unsafe_and_duplicate_links():
    async def respond(request):
        assert parse_qs(request.content.decode()) == {
            "q": [QUESTION],
            "format": ["json"],
            "safesearch": ["1"],
        }
        return httpx.Response(
            200,
            json={
                "results": [
                    {},
                    None,
                    dict(ENTRY, url="javascript:alert(1)"),
                    dict(ENTRY, url="https://secret@host.tld"),
                    ENTRY,
                    ENTRY,
                ]
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(respond), base_url="http://websearch:8080"
    ) as client:
        sources = await search(client, QUESTION)
    assert len(sources) == 1 and str(sources[0].url) == ENTRY["url"]


@pytest.mark.parametrize(
    "draft,verdict",
    [("{}", "YES"), ('{"answer":"X","sources":[2]}', "YES"), (VALID, "NO"), (VALID, "YES")],
)
def test_summary_requires_citations_and_support(draft, verdict):
    model = Mock(last_finish_reason="stop")
    model.complete.side_effect = [(draft, 1, 1), (verdict, 1, 1)]
    result = summarize(TASK, model)
    assert bool(result.summary) == (draft == VALID and verdict == "YES")


def test_web_requires_explicit_matching_outside_turn(monkeypatch):
    body = dict(question=QUESTION, session_id=str(uuid4()), request_id=str(uuid4()))
    row = dict(
        prompt=QUESTION, request_id=body["request_id"], result={"route": {"tool": "outside"}}
    )
    api = create_app((AsyncMock(), AsyncMock()))
    api.state.history = Mock(read=AsyncMock(return_value=[row]))
    lookup = AsyncMock(
        return_value=[web.Source.model_validate(dict(ENTRY, excerpt=ENTRY["content"]))]
    )
    worker = AsyncMock(return_value=WebResult(summary=Summary.model_validate_json(VALID)))
    monkeypatch.setattr(web, "search", lookup)
    monkeypatch.setattr(web, "ask_worker", worker)
    monkeypatch.delenv("WEB_SEARCH_ENABLED", raising=False)
    with TestClient(api) as client:

        def ask(**kwargs):
            return client.post("/api/v1/web", json={**body, **kwargs})

        assert ask().status_code == 404
        monkeypatch.setenv("WEB_SEARCH_ENABLED", "1")
        assert ask(question="Autre question").status_code == 403
        assert ask(question="mon SMS").status_code == 422
        row["result"]["route"]["tool"] = "diagnose"
        assert ask().status_code == 403
        lookup.assert_not_called()
        row["result"]["route"]["tool"] = "outside"
        result = ask().json()
        assert result["answer"] == "Ciel couvert." and result["sources"][0]["url"] == ENTRY["url"]
        assert worker.await_args.args[0].question == QUESTION
        worker.return_value = WebResult()
        assert ask().json()["answer"] is None
        lookup.return_value = []
        assert ask().json()["sources"] == []
        lookup.side_effect = httpx.ReadTimeout("timeout")
        assert ask().status_code == 503


def test_native_web_job_is_separate_from_sms_inference(monkeypatch, capsys):
    from io import BytesIO

    model = Mock(last_finish_reason="stop")
    model.complete.side_effect = [(VALID, 1, 1), ("YES", 1, 1)]
    monkeypatch.setattr(chat_worker, "instruct", lambda: model)
    monkeypatch.setattr(
        chat_worker.sys, "stdin", Mock(buffer=BytesIO(TASK.model_dump_json().encode() + b"\n"))
    )
    chat_worker.run_child(False)
    assert json.loads(capsys.readouterr().out)["summary"] == json.loads(VALID)


@pytest.mark.asyncio
async def test_verified_summary_crosses_worker_boundary_without_chat_messages(monkeypatch):
    import asyncio

    reader = asyncio.StreamReader()
    reader.feed_data((json.dumps({"summary": json.loads(VALID)}) + "\n").encode())
    reader.feed_eof()
    writer = Mock(drain=AsyncMock())
    monkeypatch.setattr(web, "connect_worker", AsyncMock(return_value=(reader, writer)))
    assert (await web.ask_worker(TASK)).summary == Summary.model_validate_json(VALID)
    data = json.loads(writer.write.call_args.args[0])
    assert set(data) == {"web", "request_id"} and data["web"] == TASK.model_dump(mode="json")
    writer.close.assert_called_once()


def test_individual_sms_set_preserves_questions_and_source_metadata():
    from pathlib import Path
    from scripts.ragas_eval import load_reviewed_golden

    root = Path(__file__).resolve().parents[1] / "data"
    candidates = {
        c["id"]: c
        for c in json.loads((root / "benchmark_candidates.json").read_text())
        if c["answerable"]
    }
    cases = load_reviewed_golden(root / "benchmark_golden.json")
    assert set(candidates) == {c["id"] for c in cases}
    for case in cases:
        assert case["reviewer"].strip()
        for key in (
            "question",
            "category",
            "sources",
            "supporting_passages",
            "expected_codes",
            "scope",
            "answerable",
        ):
            assert case[key] == candidates[case["id"]][key]
