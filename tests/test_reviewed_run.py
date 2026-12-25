"""Offline interruption and trace-integrity checks. All model calls are simulated."""

import json
from unittest.mock import Mock

import pytest

from app.catalogue import verified_passages
from scripts import run_ragas_v2 as run
from scripts.ragas_eval import CONTEXT_METRICS, resume_scores, load_traces


def test_measurement_resumes_without_replacing_missing_scores(tmp_path):
    batch = [{"reference": "a"}, {"reference": "b"}]
    first = [{"context_precision": 0.5, "context_recall": float("nan")}]
    second = [{"context_precision": 0.8, "context_recall": 1}]
    measure = Mock(side_effect=[first, InterruptedError, second])
    with pytest.raises(InterruptedError):
        resume_scores(batch, CONTEXT_METRICS, tmp_path, measure)
    results = resume_scores(batch, CONTEXT_METRICS, tmp_path, measure)
    assert results == [dict(context_precision=0.5, context_recall=None), second[0]]
    assert measure.call_count == 3
    assert measure.call_args.args[0] == [batch[1]]
    with pytest.raises(StopIteration):
        resume_scores([{"reference": "changed"}], CONTEXT_METRICS, tmp_path, measure)


def test_collection_is_blind_and_recovers_interrupted_turns(tmp_path, monkeypatch):
    cases = [
        dict(id=str(i), question=f"Question {i}", reference="secret", answerable=True)
        for i in range(2)
    ]
    pid, payload = next(iter(verified_passages().items()))
    citation = dict(payload, passage_id=pid, citation_id="C1")
    common = dict(
        ranking=[dict(passage_id=pid, selected=1)],
        timing_ms={"total": 10},
        retrieved=1,
        route={"tool": "diagnose"},
    )
    first = dict(
        **common,
        prompt="Question 0",
        status="answered",
        answer="Essai [C1].",
        abstention_reason=None,
    )
    second = dict(
        **common,
        prompt="Question 1",
        status="abstained",
        answer="Aucune preuve.",
        abstention_reason="unsupported_claim",
    )
    live = Mock(side_effect=[(first, [citation]), InterruptedError, (second, [])])
    monkeypatch.setattr(run, "live_turn", live)
    with pytest.raises(InterruptedError):
        run.collect_cases(None, cases, tmp_path)
    path = run.collect_cases(None, cases, tmp_path)
    assert [call.args[2] for call in live.call_args_list] == [
        "Question 0",
        "Question 1",
        "Question 1",
    ]
    assert len({call.args[1] for call in live.call_args_list}) == 3
    assert "secret" not in path.read_text()
    rows, outcomes = load_traces(path, cases)
    assert outcomes["answered"] == ["0"] and outcomes["missed"] == ["1"]
    assert "response" not in rows[1] and len(rows[1]["retrieved_contexts"]) == 1
    cases[1]["question"] = "changed"
    with pytest.raises(ValueError, match="Unrelated"):
        run.collect_cases(None, cases, tmp_path)


def test_unmeasured_contexts_cannot_be_scored(tmp_path, monkeypatch):
    turn = dict(prompt="Question", status="guidance", timing_ms={"total": 9}, ranking=[])
    monkeypatch.setattr(run, "live_turn", Mock(return_value=(turn, [])))
    with pytest.raises(ValueError, match="No measured retrieval"):
        run.collect_cases(None, [dict(id="1", question="Question")], tmp_path)
    assert json.loads((tmp_path / "turn-01.json").read_text())["done"] == turn
    assert not (tmp_path / "blind.json").exists()
