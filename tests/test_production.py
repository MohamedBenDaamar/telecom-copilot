import asyncio
import json
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from app.main import create_app
from app.retrieval import index
from scripts import production
from scripts.chat_worker import serve_client


def test_frozen_production_data_matches_original_benchmark_and_rejects_drift(tmp_path):
    docs = production.read_snapshot()
    reference = json.loads((production.ROOT / "docs/benchmarks/m2.json").read_text())
    expected = {p["id"]: p["payload"] for p in index.passages(docs, 256)}
    assert len(docs) == 34 and len(expected) == 239
    assert production.CORPUS == reference["corpus_sha256"]
    assert production.REVISION == reference["revision"]
    key = index.digest([index.REVISION, "passage-v1", expected])[:20]
    assert production.COLLECTION == f"sms_256_{key}"
    docs[0]["sections"][0]["content"] += "changed"
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps({"documents": docs, "digest": index.digest(docs)}))
    with pytest.raises(ValueError, match="M2"):
        production.read_snapshot(path)
    with pytest.raises(ValueError, match="Unexpected contents"):
        production.check_file(path, production.QWEN_SHA)


def test_prepare_preserves_existing_secrets(tmp_path):
    env = tmp_path / ".env"
    production.configure(env)
    content = env.read_bytes()
    assert env.stat().st_mode & 0o777 == 0o600
    production.configure(env)
    assert env.read_bytes() == content
    env.write_text("OTHER=value")
    with pytest.raises(ValueError, match="preserved"):
        production.configure(env)
    assert env.read_text() == "OTHER=value"


@pytest.mark.asyncio
async def test_worker_probe_runs_without_model_or_job_slot(monkeypatch):
    monkeypatch.setenv("CHAT_COLLECTION", production.COLLECTION)
    reader = asyncio.StreamReader()
    reader.feed_data(b'{"probe":"ready"}\n')
    writer = Mock(drain=AsyncMock())
    with patch("scripts.chat_worker.run_job") as run:
        await asyncio.wait_for(serve_client(reader, writer, asyncio.Semaphore(0)), 1)
        run.assert_not_called()
    writer.write.assert_called_once_with(production.COLLECTION.encode() + b"\n")
    writer.close.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", [production.COLLECTION, "", "other"])
async def test_readiness_requires_matching_worker_but_health_does_not(monkeypatch, reply):
    monkeypatch.setenv("CHAT_COLLECTION", production.COLLECTION)
    monkeypatch.setenv("CHAT_WORKER_PORT", "18768")
    api = create_app((AsyncMock(return_value=True), AsyncMock(return_value=True)))
    reader = AsyncMock()
    reader.readline.return_value = reply.encode() + b"\n"
    writer = Mock(drain=AsyncMock(), wait_closed=AsyncMock())
    async with (
        api.router.lifespan_context(api),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url="http://test") as client,
    ):
        with patch("asyncio.open_connection", return_value=(reader, writer)) as connect:
            assert (await client.get("/health")).status_code == 200
            connect.assert_not_called()
            response = await client.get("/ready")
            assert connect.await_args.args[1] == 18768
            expected = reply == production.COLLECTION
            assert response.status_code == (200 if expected else 503)
            assert response.json()["worker"] is expected
            writer.wait_closed.assert_awaited_once()
