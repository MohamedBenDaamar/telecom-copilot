import asyncio
from unittest.mock import Mock
import pytest
from app.catalogue import verified_passages
from app.services.rag_engine import rank, calibrated_score, generate
from app.schemas.chat import Answer


def pool():
    return [
        dict(id=k, payload=p, dense_score=0.6, bm25_score=0.1, rrf_score=0.025)
        for k, p in verified_passages().items()
        if p["code"] in ("30003", "30007")
    ]


def test_bge_input_cap_scoring_and_original_chunks():
    model = Mock()
    hits = pool()
    model.score.side_effect = lambda q, items: list(range(len(items)))
    evidence, trace = asyncio.run(rank("x", hits, ["30003"], ["Description"], 5, model))
    model.score.assert_called_once_with("x", hits[:20])
    assert len(evidence) == 5 and len(trace) == min(20, len(hits))
    assert trace[0]["logit"] == len(trace) - 1
    assert any(e.section == "Description" and e.code == "30003" for e in evidence)
    assert all(verified_passages()[e.passage_id]["content"] == e.content for e in evidence)
    assert calibrated_score(0) == 0.5 and calibrated_score(-1000) < 0.001
    with pytest.raises(ValueError):
        calibrated_score(float("nan"))
    assert asyncio.run(rank("x", [], [], [], 5, model)) == ([], [])
    with pytest.raises(ValueError, match="Duplicate"):
        asyncio.run(rank("x", hits[:1] * 2, [], [], 5, model))


def test_comparison_preserves_coverage_and_binds_score():
    hits = [h for h in pool() if not h["payload"]["offset"]]
    evidence, trace = asyncio.run(
        rank(
            "x",
            hits,
            ["30003", "30007"],
            ["Description", "Possible solutions"],
            4,
            Mock(score=lambda q, h: [0] * len(h)),
        )
    )
    assert {(e.code, e.section) for e in evidence} == {
        (c, s) for c in ("30003", "30007") for s in ("Description", "Possible solutions")
    }
    from dataclasses import asdict

    data = dict(
        route=dict(tool="diagnose", codes=["30003", "30007"]),
        status="answered",
        answer=" ".join(f"{e.code} [{e.citation_id}]." for e in evidence),
        citations=[asdict(e) for e in evidence],
        ranking=trace,
        abstention_reason=None,
        retrieved=4,
        retrieval_ms=1,
        raw_first_token_ms=1,
        generation_ms=1,
        validation_ms=1,
    )
    Answer.model_validate(data)
    data["citations"][0]["score"] = 0.001
    with pytest.raises(ValueError, match="relevance"):
        Answer.model_validate(data)
    data["ranking"][0]["rank"] = 2
    with pytest.raises(ValueError, match="ranking"):
        Answer.model_validate(data)


def test_bounded_repair_and_empty_evidence():
    model = Mock()
    model.generate_with_timings.return_value = ("bad [C99].", 1, 2)
    assert generate("x", [], model, False, False)[0].status == "abstained"
    assert generate("x", [], model, False, True)[0].status == "abstained"
    assert model.generate_with_timings.call_count == 2
