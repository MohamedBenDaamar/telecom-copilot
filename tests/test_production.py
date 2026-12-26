import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, Mock, patch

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


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "collection,count", [("other", 239), (production.COLLECTION, 238), (production.COLLECTION, 239)]
)
async def test_vector_readiness_requires_published_collection_and_exact_count(
    monkeypatch, collection, count
):
    from app.storage import connections

    for key in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
        monkeypatch.setenv(key, "fixture")
    monkeypatch.setenv("CHAT_COLLECTION", production.COLLECTION)
    engine = MagicMock(dispose=AsyncMock())

    def respond(request):
        if request.url.path == "/readyz":
            return httpx.Response(200)
        if request.url.path == "/aliases":
            return httpx.Response(
                200,
                json={
                    "result": {
                        "aliases": [{"alias_name": "sms_current", "collection_name": collection}]
                    }
                },
            )
        assert request.url.path == "/collections/sms_current/points/count"
        assert json.loads(request.content) == {"exact": True}
        return httpx.Response(200, json={"result": {"count": count}})

    client = httpx.AsyncClient(transport=httpx.MockTransport(respond), base_url="http://test")
    with (
        patch("app.storage.create_async_engine", return_value=engine),
        patch("app.storage.httpx.AsyncClient", return_value=client),
    ):
        async with connections() as ((_, vector_ready), _):
            assert await vector_ready() is (collection == production.COLLECTION and count == 239)


def test_recorded_production_state_survives_restart_recreation_and_reindex():
    root = production.ROOT / "docs/benchmarks/m8"
    receipt = json.loads((root / "receipt.json").read_text())
    before = json.loads((root / "before.json").read_text())
    for stage in ("restarted", "recreated", "reindexed"):
        assert json.loads((root / f"{stage}.json").read_text()) == before
    payloads = {p["id"]: p["payload"] for p in index.passages(production.read_snapshot(), 256)}
    assert index.digest(payloads) == before["inventory_sha256"]
    assert before["points"] == len(payloads)
    assert receipt["comparison"]["done"]["request_id"] == before["request_ids"][0]
    assert before["cancelled_absent"] == receipt["cancelled"]["id"]
    assert before["cancelled_absent"] not in before["request_ids"]
    assert receipt["cancelled"]["worker"][-1].endswith("exit=-9")
    assert before["citations"] == [
        c["passage_id"] for c in receipt["comparison"]["result"]["citations"]
    ]
    assert all(p in payloads for p in before["citations"])
    assert receipt["restored"] and not receipt["errors"]


@pytest.mark.asyncio
async def test_verify_production_rejects_partial_turn_or_corrupt_citation():
    from scripts.verify_production import inspect

    root = production.ROOT / "docs/benchmarks/m8"
    receipt = json.loads((root / "receipt.json").read_text())
    payloads = {p["id"]: p["payload"] for p in index.passages(production.read_snapshot(), 256)}
    answer = receipt["comparison"]
    row = {
        "request_id": answer["done"]["request_id"],
        "prompt": receipt["posts"][0]["prompt"],
        "result": answer["result"],
    }
    other = {
        "request_id": "outside",
        "prompt": receipt["posts"][2]["prompt"],
        "result": receipt["outside"],
    }
    rows = [row]

    def respond(request):
        if request.url.path == "/ready":
            return httpx.Response(200, json={"worker": True, "postgres": True, "qdrant": True})
        return httpx.Response(
            200, json=rows if receipt["posts"][0]["session_id"] in request.url.path else [other]
        )

    with patch("scripts.verify_production.inventory", return_value=payloads):
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(respond), base_url="http://test"
        ) as client:
            assert (await inspect(receipt, client, None))["points"] == 239
            rows.append({"request_id": receipt["cancelled"]["id"]})
            with pytest.raises(ValueError, match="partial"):
                await inspect(receipt, client, None)
            rows.pop()
            row["result"]["citations"][0]["content"] = "unrelated text"
            with pytest.raises(ValueError, match="Citation differs"):
                await inspect(receipt, client, None)


def test_portable_streaming_contract(monkeypatch):
    import sys
    from types import SimpleNamespace
    from app.inference.portable import PortableModel

    class Streamer:
        def __init__(self, tokenizer, **options):
            assert options["skip_prompt"] and options["skip_special_tokens"]

    tokenizer = Mock(return_value={"input_ids": SimpleNamespace(shape=[1, 2])})
    tokenizer.apply_chat_template.return_value = "request"

    def generate(**kwargs):
        assert not kwargs["do_sample"]
        for piece in ("Test ", "message"):
            kwargs["streamer"].on_finalized_text(piece)
        return [[4, 5, 6, 7]]

    model = Mock(generate=generate)
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(float32="float"))
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            TextStreamer=Streamer,
            AutoTokenizer=Mock(from_pretrained=Mock(return_value=tokenizer)),
            AutoModelForCausalLM=Mock(from_pretrained=Mock(return_value=Mock(eval=lambda: model))),
        ),
    )
    provider = PortableModel("/weights/qwen")
    pieces = []
    text, first, _ = provider.complete("question", 3, "guide", emit=pieces.append)
    assert text == "Test message" and first is not None and pieces == ["Test ", "message"]
    assert provider.last_finish_reason == "stop"
    provider.complete("question", 2)
    assert provider.last_finish_reason == "length"


@pytest.mark.parametrize("explicit", [False, True])
def test_native_worker_keeps_preflight_hub_cache(monkeypatch, tmp_path, explicit):
    """The reranker can change HF_HOME between parent and worker imports."""
    import os
    import sys
    from types import SimpleNamespace

    from app import generation

    hub = str(tmp_path / "prepared" / "hub")
    monkeypatch.delenv("HF_HUB_CACHE", raising=False)
    monkeypatch.delenv("HF_HOME", raising=False)
    if explicit:
        monkeypatch.setenv("HF_HUB_CACHE", hub)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(production.platform, "machine", lambda: "arm64")
    fake = SimpleNamespace(
        snapshot_download=Mock(return_value=str(tmp_path / "qwen")),
        constants=SimpleNamespace(HF_HUB_CACHE=hub),
    )
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake)
    monkeypatch.setattr(production, "check_encoder", Mock())
    monkeypatch.setattr(production, "check_file", Mock())
    monkeypatch.setattr(production, "Encoder", MagicMock())
    monkeypatch.setattr(generation.NativeInstruct, "__init__", lambda self: None)
    monkeypatch.setattr(generation.NativeInstruct, "complete", Mock(return_value=("yes", 1, 2)))
    monkeypatch.setattr(
        production, "check_reranker", lambda prepare: os.environ.setdefault("HF_HOME", "bge")
    )
    launch = Mock()
    monkeypatch.setattr(os, "execv", launch)
    with patch.dict(os.environ):
        production.native(False)
        launch.assert_called_once()
        assert os.getenv("HF_HUB_CACHE") == hub
