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


def test_clarification_is_a_miss_but_has_no_metric_inputs(tmp_path, monkeypatch):
    from scripts.ragas_eval import evaluate_populations

    pid, payload = next(iter(verified_passages().items()))
    cases = [
        dict(id=str(i), question=str(i), reference="secret", answerable=True) for i in range(3)
    ]
    for i in range(3):
        done = dict(
            prompt=str(i),
            timing_ms={"total": 10},
            session_id=str(i),
            request_id=str(i),
            retrieved=1,
            ranking=[dict(passage_id=pid, selected=1)],
            route={"tool": "diagnose"},
            status="answered",
            answer="Essai [C1].",
            abstention_reason=None,
        )
        citations = [dict(payload, passage_id=pid, citation_id="C1")]
        if i == 1:
            done.update(
                status="guidance",
                route={"tool": "clarify"},
                retrieved=0,
                ranking=[],
                answer="Pouvez-vous préciser ?",
            )
            citations = []
        if i == 2:
            done.update(
                status="abstained", answer="Aucune preuve.", abstention_reason="unsupported_claim"
            )
            citations = []
        run.save(
            tmp_path / f"turn-{i + 1:02}.json", dict(id=str(i), done=done, citations=citations)
        )

    monkeypatch.setattr(run, "live_turn", Mock(side_effect=AssertionError))
    path = run.collect_cases(None, cases, tmp_path, saved_only=True)
    rows, outcomes = load_traces(path, cases)
    assert outcomes["answered"] == ["0"]
    assert outcomes["missed"] == ["1", "2"]
    assert outcomes["no_retrieval"] == ["1"]

    def batch(inputs, names):
        assert [item["user_input"] for item in inputs] == (
            ["0", "2"] if names == CONTEXT_METRICS else ["0"]
        )
        return [dict.fromkeys(names, 0.25) for _ in inputs]

    values, summary = evaluate_populations(rows, batch)
    assert values[1] == {}
    assert summary["context_precision"]["eligible"] == 2
    assert summary["faithfulness"]["eligible"] == 1
    original = json.loads(path.read_text())
    for change in (
        {"route": {"tool": "diagnose"}},
        {"retrieved": 1},
        {"answer": "Essai [C1]."},
        {"ranking": [{}]},
        {"citations": [{}]},
        {"evidence": [{}]},
        {"contexts": ["x"]},
    ):
        doc = json.loads(path.read_text())
        doc["traces"][1].update(change)
        (tmp_path / "bad").write_text(json.dumps(doc))
        with pytest.raises(ValueError, match="Invalid clarification"):
            load_traces(tmp_path / "bad", cases)
    assert json.loads(path.read_text()) == original
    (tmp_path / "turn-02.json").unlink()
    with pytest.raises(FileNotFoundError):
        run.collect_cases(None, cases, tmp_path, saved_only=True)


def test_diagnostic_missing_context_still_fails():
    from scripts.campaign_v2 import trace

    with pytest.raises(ValueError, match="No measured retrieval"):
        trace(
            {"id": "test"},
            {"status": "answered", "route": {"tool": "diagnose"}, "retrieved": 0, "ranking": []},
            [],
        )
