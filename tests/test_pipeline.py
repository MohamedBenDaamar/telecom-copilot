"""Real planner parser, retrieval fusion, projection, grounding and response boundary."""

import ast
from pathlib import Path
from unittest.mock import Mock, AsyncMock

import pytest
from app.catalogue import verified_passages
from app.retrieval import hybrid
from app.schemas.chat import WorkerRequest
from app.inference.conversation import ConversationalModel
from scripts import chat_worker as worker


def test_production_modules_never_read_benchmark_or_reference_data():
    for path in [*Path("app").rglob("*.py"), Path("scripts/chat_worker.py")]:
        source = path.read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert not (node.module or "").startswith("scripts")
            if isinstance(node, ast.Import):
                assert not any(x.name.startswith("scripts") for x in node.names)
        for name in ("benchmark_candidates.json", "benchmark_golden.json", "catalogue.fr.csv"):
            assert name not in source


@pytest.mark.asyncio
async def test_comparison_uses_both_indexes_and_real_validation(monkeypatch, capsys):
    docs = [
        dict(id=k, payload=p)
        for k, p in verified_passages().items()
        if p["code"] in ("30003", "30007")
    ]
    index = hybrid.BM25(docs)

    async def dense(http, vector, *, code, **kwargs):
        return [dict(d, score=0.75) for d in docs if d["payload"]["code"] == code]

    reranker = Mock()
    reranker.score.side_effect = lambda q, items: [
        3.0 if not d["payload"]["offset"] else -1 for d in items
    ]
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    generated = []

    def complete(data, limit, system=None, *, emit=None):
        if limit == 144:
            return '{"tool":"diagnose","topic":"both"}', 1, 1
        if emit:
            import json

            for item in json.loads(data)["passages"]:
                if item["offset"] or item["section"] == "Possible causes":
                    continue
                text = (
                    f"{item['code']} "
                    + (
                        "vérifiez les conditions"
                        if item["section"] == "Possible solutions"
                        else "description"
                    )
                    + f" [{item['citation_id']}]."
                )
                emit(text)
                generated.append(text)
            return " ".join(generated), 1, 2
        return "YES", 1, 1

    model.complete = complete
    monkeypatch.setattr(worker, "instruct", lambda: model)
    monkeypatch.setattr(worker, "cross_encoder", lambda: reranker)
    monkeypatch.setattr(worker, "encoder", lambda: Mock(encode=lambda *args: [[1]]))
    monkeypatch.setattr(worker, "index_for_turn", AsyncMock(return_value=("trial", index)))
    monkeypatch.setattr(hybrid, "search", dense)
    result = await worker.infer(
        WorkerRequest(
            prompt="Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?"
        )
    )
    assert result.status == "answered", result.abstention_reason
    assert result.route.tool == "diagnose"
    assert len(result.citations) == 4
    assert 4 <= len(result.ranking) <= 20
    assert len([s for s in capsys.readouterr().out.splitlines() if s.startswith("delta ")]) == 4
    reranker.score.assert_called_once()
