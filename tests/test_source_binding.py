import json
from unittest.mock import AsyncMock, Mock

import pytest

from app.catalogue import verified_passages
from app.generation import Evidence
from app.inference.conversation import ConversationalModel
from app.schemas.chat import WorkerRequest
from app.services.orchestrator import select_tool
from app.services.rag_engine import generate


def sample(code="30005", section="Possible solutions", marker=1):
    key, row = next(
        (k, v)
        for k, v in verified_passages().items()
        if v["code"] == code and v["section"] == section and v["offset"] == 0
    )
    return Evidence.from_hit(dict(id=key, payload=row), marker)


def test_claim_source_selected_by_model_and_verified():
    m = object.__new__(ConversationalModel)
    m.last_finish_reason = "stop"
    m.emit = Mock()
    m.complete = Mock(
        side_effect=[
            ('{"claims":[{"source":"C2","phrase":"Vérifiez le format du numéro."}]}', 1, 2),
            ("YES", 1, 2),
            ("COMPLETE", 1, 2),
        ]
    )
    e = [sample(section="Description"), sample(marker=2)]
    result, *_ = generate("Quel contrôle pour 30005 ?", e, m, True)
    assert result.status == "answered" and "[C2]" in result.answer
    assert result.citations[0]["passage_id"] == e[1].passage_id
    m.emit.assert_not_called()
    assert json.loads(m.complete.call_args_list[0].args[0])["passages"][1]["source"] == "C2"


@pytest.mark.parametrize(
    "bad",
    [
        "texte libre",
        '{"claims":[]}',
        '{"claims":[{"phrase":"Une erreur."}]}',
        '{"claims":[{"source":"C9","phrase":"Texte."}]}',
        '{"claims":[{"source":"C1","phrase":"Code 30006."}]}',
        '{"claims":[{"source":"C1","phrase":"Essai [C2]."}]}',
    ],
)
def test_no_automatic_attachment_to_unknown_or_missing_sources(bad):
    m = object.__new__(ConversationalModel)
    m.complete = Mock(return_value=(bad, 1, 2))
    m.last_finish_reason = "stop"
    result, *_ = generate("Question ciblée ?", [sample()], m, True)
    assert result.status == "abstained" and not result.citations


def test_binding_does_not_bypass_entailment():
    m = object.__new__(ConversationalModel)
    m.last_finish_reason = "stop"
    m.complete = Mock(
        side_effect=[
            ('{"claims":[{"source":"C1","phrase":"Cette adresse est bloquée."}]}', 1, 2),
            ("NO", 1, 2),
        ]
        * 2
    )
    result, *_ = generate("Question ciblée ?", [sample()], m, True)
    assert result.abstention_reason == "unsupported_claim"


@pytest.mark.asyncio
@pytest.mark.parametrize("topic", ["meaning", "cause", "check", "both"])
async def test_ranked_passages_reach_generation_in_order(monkeypatch, topic):
    from scripts import chat_worker as worker

    rows = [
        sample(section="Possible causes"),
        sample(marker=2),
        sample(section="Description", marker=3),
    ]
    ranked = [
        dict(passage_id=e.passage_id, selected=i, rank=i, dense=0.5, bm25=1, rrf=0.02, logit=0.5)
        for i, e in enumerate(rows, 1)
    ]
    model = Mock(last_finish_reason="stop")
    model.complete.return_value = (json.dumps({"tool": "diagnose", "topic": topic}), 1, 2)
    model.generate_with_timings.return_value = ("[ABSTAIN]", 1, 2)
    monkeypatch.setattr(worker, "instruct", lambda: model)
    monkeypatch.setattr(worker, "encoder", lambda: Mock(encode=lambda *args: [[1]]))
    monkeypatch.setattr(worker, "index_for_turn", AsyncMock(return_value=("trial", None)))
    monkeypatch.setattr(worker, "retrieve", AsyncMock(return_value=[]))
    monkeypatch.setattr(worker, "cross_encoder", Mock())
    monkeypatch.setattr(worker, "rank", AsyncMock(return_value=(rows, ranked)))

    result = await worker.infer(WorkerRequest(prompt="Erreur 30005 ?", top_k=3))
    assert model.generate_with_timings.call_args.args[1] == rows
    assert result.retrieved == 3
    assert [r.model_dump(mode="json") for r in result.ranking] == ranked


def test_route_specific_requests_and_symptom_comparison():
    model = Mock(last_finish_reason="stop")
    model.complete.return_value = ('{"tool":"lookup","topic":"meaning"}', 1, 2)
    plan, route = select_tool(
        WorkerRequest(prompt="Où consulter les traces de livraison pour 30004 ?"), model
    )
    assert route.tool == "diagnose" and plan.topic == "meaning"
    model.complete.return_value = ('{"tool":"diagnose"}', 1, 2)
    assert (
        select_tool(
            WorkerRequest(
                prompt="Quelle différence entre un SMS filtré et un téléphone hors ligne ?"
            ),
            model,
        )[1].tool
        == "diagnose"
    )
    model.complete.return_value = ('{"tool":"clarify"}', 1, 2)
    assert (
        select_tool(WorkerRequest(prompt="Quelle différence entre un vélo et un train ?"), model)[
            1
        ].tool
        == "clarify"
    )


def test_frozen_retrieval_replay_preserves_every_original_exact_match():
    from scripts.audit_grounding import audit

    replay = audit()
    assert replay["totals"]["original"]["passages"] > replay["totals"]["focused"]["passages"]
    for row in replay["rows"]:
        assert row["focused"]["exact"] == row["original"]["exact"]
        assert row["focused"]["sections"] == row["original"]["sections"]


def test_private_structured_format_is_not_streamed_even_on_truncation():
    model = object.__new__(ConversationalModel)
    model.emit = Mock()
    model.last_finish_reason = "length"
    model.complete = Mock(return_value=('{"claims":[', 1, 2))
    assert model.generate("Un incident ?", [sample()]) == "[ABSTAIN]"
    model.emit.assert_not_called()


@pytest.mark.asyncio
async def test_preserve_actions_when_planner_favours_causes():
    from pathlib import Path
    from app.services.rag_engine import rank

    root = Path(__file__).resolve().parents[1] / "docs/benchmarks"
    frozen = json.loads((root / "claims-cause-ranks.json").read_text())
    turns = {t["id"]: t for t in json.loads((root / "claims-blind.json").read_text())["traces"]}
    registry = verified_passages()
    from scripts.audit_grounding import stats

    cases = {
        row["id"]: row
        for row in json.loads((root.parents[1] / "data/benchmark_golden.json").read_text())
    }
    totals = [0, 0]
    assert len(frozen) == 5
    for case in frozen:
        turn = turns[case["id"]]
        ranking = case["ranking"]
        pool = [
            dict(
                id=r["passage_id"],
                payload=registry[r["passage_id"]],
                dense_score=r["dense"],
                bm25_score=r["bm25"],
                rrf_score=r["rrf"],
            )
            for r in ranking
        ]
        evidence, trace = await rank(
            turn["question"],
            pool,
            case["codes"],
            case["limit"],
            Mock(score=lambda q, h: [r["logit"] for r in ranking]),
        )
        # Reproduce the earlier section-only selection before testing the correction.
        original = [e.passage_id for e in evidence if e.section == "Possible causes"]
        assert original == [item["passage_id"] for item in turn["evidence"]]
        assert any(e.section == "Possible solutions" for e in evidence)
        assert set(original) <= {e.passage_id for e in evidence}
        assert [e.passage_id for e in evidence] == [r["passage_id"] for r in trace if r["selected"]]
        assert len(evidence) == case["limit"]
        totals[0] += stats(cases[case["id"]], [e for e in evidence if e.passage_id in original])[
            "exact"
        ]
        totals[1] += stats(cases[case["id"]], evidence)["exact"]
    assert totals == [0, 5]
