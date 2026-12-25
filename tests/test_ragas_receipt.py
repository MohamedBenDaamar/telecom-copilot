"""Verify the archived V2 campaign offline, independently of the judge and its cache."""

import hashlib
import json
from pathlib import Path
from statistics import fmean

import pytest

from app.catalogue import verified_passages
from scripts.ragas_eval import load_reviewed_golden, load_traces

ROOT = Path(__file__).resolve().parents[1]
BLIND = ROOT / "docs/benchmarks/v2-reviewed-blind.json"
SCORES = ROOT / "docs/benchmarks/v2-reviewed-ragas.json"


@pytest.mark.parametrize(
    "prefix, answered, gaps, passages, citations",
    [
        ("v2-reviewed", 13, ["SMS-14"], 124, 21),
        ("claims", 17, [], 78, 29),
    ],
)
def test_blind_dialogue_population_and_evidence(prefix, answered, gaps, passages, citations):
    blind = BLIND.with_name(f"{prefix}-blind.json")
    cases = load_reviewed_golden(ROOT / "data/benchmark_golden.json")
    rows, outcomes = load_traces(blind, cases)
    assert len(cases) == len(rows) == 27
    assert len(outcomes["answered"]) == answered and len(outcomes["missed"]) == 27 - answered
    assert outcomes.get("no_retrieval", []) == gaps
    registry = verified_passages()
    traces = json.loads(blind.read_text())["traces"]
    for source in traces:
        assert len(source["contexts"]) == len(source["evidence"]) == source["retrieved"]
        assert bool(source["retrieved"]) == (source["status"] != "guidance")
        for item in source["evidence"]:
            registered = registry[item["passage_id"]]
            for field in ("code", "source", "title", "section", "content"):
                assert item[field] == registered[field]
    assert sum(len(t["evidence"]) for t in traces) == passages
    assert sum(len(t["citations"]) for t in traces) == citations


@pytest.mark.parametrize("prefix", ["v2-reviewed", "claims"])
def test_local_scores_binding_and_denominators(prefix):
    blind = BLIND.with_name(f"{prefix}-blind.json")
    doc = json.loads(SCORES.with_name(f"{prefix}-ragas.json").read_text())
    assert doc["trace_receipt_sha256"] == hashlib.sha256(blind.read_bytes()).hexdigest()
    assert doc["ragas_version"] == "0.2.15"
    assert doc["inference"] == "local_only"
    assert doc["llm_model"] == "mlx-community/Qwen2.5-3B-Instruct-4bit"
    assert doc["embedding_model"] == "Xenova/multilingual-e5-small"
    traces = json.loads(blind.read_text())["traces"]
    ids = {t["id"] for t in traces}
    responses = {t["id"] for t in traces if t["status"] == "answered"}
    retrievals = {t["id"] for t in traces if t["retrieved"] > 0}
    assert set(doc["scores"]) == ids
    assert set(doc["outcomes"]["answered"]) == responses
    assert set(doc["outcomes"]["missed"]) == ids - responses
    assert set(doc["outcomes"].get("no_retrieval", [])) == ids - retrievals
    assert doc["answerable_count"] == len(ids)
    assert doc["answerable_coverage"] == pytest.approx(len(responses) / len(ids))
    populations = {
        "faithfulness": responses,
        "answer_relevancy": responses,
        "context_precision": retrievals,
        "context_recall": retrievals,
    }
    assert doc["metrics"].keys() == populations.keys()
    for key, row in doc["scores"].items():
        assert set(row) == {m for m, population in populations.items() if key in population}
    for name, population in populations.items():
        available = [
            doc["scores"][k][name] for k in population if doc["scores"][k][name] is not None
        ]
        summary = doc["metrics"][name]
        assert summary["eligible"] == len(population)
        assert summary["scored"] == len(available)
        assert (
            summary["mean"] == pytest.approx(fmean(available))
            if available
            else summary["mean"] is None
        )
    assert doc["missing_scores"] == {
        key: [m for m, value in row.items() if value is None]
        for key, row in doc["scores"].items()
        if None in row.values()
    }
