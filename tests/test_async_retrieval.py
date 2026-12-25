"""Exercise retrieval orchestration with in-memory responses and temporary caches."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from app.retrieval import benchmark, corpus, hybrid

pytestmark = pytest.mark.asyncio


async def test_refresh_fallback_cache_integrity_and_failed_refresh(tmp_path, monkeypatch):
    row = corpus.catalog()[0]
    snapshot = tmp_path / "source.json"
    monkeypatch.setattr(corpus, "CACHE", tmp_path)
    monkeypatch.setattr(corpus, "SNAPSHOT", snapshot)
    monkeypatch.setattr(corpus, "catalog", lambda: [row])
    text = "The destination handset is not reachable."
    html = f"""<nav><p>ignore</p></nav><h1>Error {row["code"]}</h1>
    <h2>Description</h2><p>{text}</p><footer><p>ignore</p></footer>"""
    requests = []

    def handle(request):
        requests.append(str(request.url))
        if len(requests) == 2:
            return httpx.Response(200, html=html)
        return httpx.Response(503)

    factory = httpx.AsyncClient
    with (
        patch(
            "app.retrieval.corpus.httpx.AsyncClient",
            side_effect=lambda **kw: factory(transport=httpx.MockTransport(handle), **kw),
        ),
        patch("app.retrieval.corpus.asyncio.sleep", new_callable=AsyncMock),
    ):
        result = await corpus.collect()
        assert result[0]["sections"] == [{"section": "Description", "content": text}]
        assert await corpus.collect() == result
        assert requests == [row["url"] + ".md", row["url"]]
        with pytest.raises(RuntimeError, match="Incomplete corpus"):
            await corpus.collect(refresh=True)
        assert len(requests) == 5
        assert await corpus.collect() == result
        snapshot.write_text(snapshot.read_text().replace(text, "tampering"))
        with pytest.raises(ValueError, match="Corrupt"):
            await corpus.collect()


async def test_hybrid_runs_concurrently_and_reranks_after_fusion():
    started = asyncio.Event()
    loop = asyncio.get_running_loop()
    ready = asyncio.Event()

    async def dense(*args, **kwargs):
        started.set()
        await ready.wait()
        return [{"id": key, "score": 0.9, "payload": {}} for key in ("a", "b")]

    def lexical(*args, **kwargs):
        loop.call_soon_threadsafe(ready.set)
        assert asyncio.run_coroutine_threadsafe(started.wait(), loop).result(timeout=1)
        return [{"id": "b", "score": 42, "payload": {}}]

    bm25 = Mock(search=Mock(side_effect=lexical))
    model = Mock()
    model.score.return_value = [0.2, 0.8]
    with patch.object(hybrid, "search", side_effect=dense) as search:
        result = await asyncio.wait_for(
            hybrid.hybrid_search(
                None, [1.0], "test", bm25, candidates=2, limit=1, code="30003", reranker=model
            ),
            2,
        )
    for call in (search, bm25.search):
        assert call.call_args.kwargs["code"] == "30003"
        assert call.call_args.kwargs["limit"] == 2
    assert [h["id"] for h in result["rrf"]] == ["b", "a"]
    assert [h["rrf_score"] for h in result["rrf"]] == pytest.approx([1 / 62 + 1 / 61, 1 / 61])
    assert [h["id"] for h in result["reranked"]] == ["a"]
    assert result["reranked"][0]["rerank_score"] == 0.8


@pytest.mark.parametrize("fault", [None, "reimport", "alias"])
async def test_segmentation_receipt_requires_repeatable_import_and_alias(
    tmp_path, monkeypatch, fault
):
    monkeypatch.setattr(benchmark, "CACHE", tmp_path)
    docs = [{"code": r["code"], "sections": []} for r in corpus.catalog()]
    http = AsyncMock()
    http.get.return_value = httpx.Response(200, json={"version": "test"})
    model = Mock()
    model.encode.return_value = [[0.1] * benchmark.DIM]
    config = {
        "params": {"vectors": {"distance": "Cosine", "size": benchmark.DIM}},
        "hnsw_config": {"m": 16},
    }
    hits = [
        {
            "id": str(i),
            "score": 1 - i / 10,
            "payload": {"code": d["code"], "category": "destination"},
        }
        for i, d in enumerate(docs[:5])
    ]
    imports = [("small", 20), ("large", 10), ("large", 11 if fault == "reimport" else 10)]

    async def search(http, vector, **params):
        if fault == "alias" and "name" not in params:
            return hits[::-1]
        return hits

    receipt = tmp_path / "benchmark.json"
    with (
        patch.object(benchmark, "ingest", side_effect=imports) as ingest,
        patch.object(benchmark, "api", return_value={"config": config}),
        patch.object(benchmark, "search", side_effect=search) as query,
        patch.object(benchmark, "publish") as publish,
    ):
        if fault:
            reason = "Second import" if fault == "reimport" else "Published collection"
            with pytest.raises(RuntimeError, match=reason):
                await benchmark.benchmark(http, model, docs)
            assert not receipt.exists()
            if fault == "reimport":
                publish.assert_not_awaited()
            return
        result = await benchmark.benchmark(http, model, docs)
        assert [c.args[-1] for c in ingest.await_args_list] == [256, 512, 512]
        assert query.await_count == 2 * (1 + 10 * 3) + 2
        publish.assert_awaited_once_with(http, "large")
        assert result["selected"] == 512 and result["reindexed"] == 10
        assert json.loads(receipt.read_text()) == result


async def test_probe_rejects_unstable_top_five():
    hits = [{"payload": {"code": str(i)}} for i in range(5)]
    cases = [{"question": "test", "expected": ["1"], "id": "test"}]
    model = Mock()
    model.encode.return_value = [[1.0]]
    with patch.object(benchmark, "search", side_effect=[hits, hits, hits[::-1]]):
        with pytest.raises(RuntimeError, match="unstable"):
            await benchmark.probe(None, model, "test", cases)
