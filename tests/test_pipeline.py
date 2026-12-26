"""Real planner parser, retrieval fusion, projection, grounding and response boundary."""

import ast
import json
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
        assert emit is None
        if limit == 144:
            return '{"tool":"diagnose","topic":"both"}', 1, 1
        if "passages" in json.loads(data):
            passages = json.loads(data)["passages"]
            generated.extend(passages)
            return (
                json.dumps(
                    {
                        "claims": [
                            {"source": p["source"], "phrase": f"Information {i}."}
                            for i, p in enumerate(passages[:4])
                        ]
                    }
                ),
                1,
                2,
            )
        if "answer" in json.loads(data):
            return "COMPLETE", 1, 1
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
    # Ranking reserves passages for both codes. Keep the fifth passage even
    # when the answer only cites the four requested definitions and checks.
    selected = [r for r in result.ranking if r.selected is not None]
    assert result.retrieved == 5
    assert [r.selected for r in selected] == [1, 2, 3, 4, 5]
    for citation in result.citations:
        assert selected[int(citation.citation_id[1:]) - 1].passage_id == citation.passage_id
    assert 5 <= len(result.ranking) <= 20
    assert len(generated) == 5
    assert capsys.readouterr().out.count("delta ") == 0
    assert reranker.score.call_count == len(result.route.codes)
    for call in reranker.score.call_args_list:
        query, candidates = call.args
        assert len({c["payload"]["code"] for c in candidates}) == 1
        assert candidates[0]["payload"]["title"] in query


@pytest.mark.parametrize(
    "prompt,tool,category,expected",
    [
        ("what r the diff codes err ?", "catalogue", "message", None),
        ("what r the diff codes err ?", "clarify", "message", None),
        ("Liste des erreurs de filtrage", "catalogue", "filtrage", "filtrage"),
        ("Liste des erreurs d’expéditeur", "catalogue", "expediteur", "expediteur"),
        ("All error codes", "catalogue", "compte", None),
    ],
)
def test_only_explicit_catalogue_categories(prompt, tool, category, expected):
    from app.services.orchestrator import select_tool
    from app.catalogue import catalogue

    model = Mock(last_finish_reason="stop")
    span = prompt.split()[-1] if expected else "absent"
    model.complete.return_value = (
        json.dumps(dict(tool=tool, category=category, category_span=span)),
        1,
        1,
    )
    _, route = select_tool(WorkerRequest(prompt=prompt), model)
    if tool == "clarify":
        assert route.tool == "clarify" and not route.codes
        return
    assert route.tool == "catalogue"
    assert route.category == expected
    assert (
        route.codes
        == [c for c, row in catalogue().items() if not expected or row["category"] == expected][:5]
    )


def test_request_for_list_respects_scope_and_filters():
    from app.services.orchestrator import select_tool

    model = Mock(last_finish_reason="stop")
    model.complete.return_value = ('{"tool":"outside"}', 1, 1)
    _, route = select_tool(WorkerRequest(prompt="List all HTTP error codes"), model)
    assert route.tool == "outside"
    model.complete.return_value = ('{"tool":"catalogue"}', 1, 1)
    _, route = select_tool(
        WorkerRequest(prompt="List all codes", filters={"category": "compte"}), model
    )
    assert route.tool == "catalogue" and route.category == "compte"
    _, route = select_tool(WorkerRequest(prompt="List all codes 444"), model)
    assert route.reason == "unknown"


@pytest.mark.parametrize("bad_output", ["", "[ABSTAIN]", "Autre code 30001.", "Texte [C2]."])
def test_bad_comparison_output_cannot_assign_its_own_sources(bad_output):
    from app.generation import Evidence

    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=(bad_output, 2, 3))
    rows = [
        Evidence.from_hit(dict(id=k, payload=p), i)
        for i, (k, p) in enumerate(verified_passages().items(), 1)
        if p["code"] in ("30005", "30006") and p["section"] == "Description" and not p["offset"]
    ]
    assert model.generate("30005 vs 30006", rows) in ("", "[ABSTAIN]")
    model.complete.assert_called_once()


def test_comparison_requires_complete_and_semantically_verified_rows():
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=("NO", 1, 1))
    q = "Quelle différence entre 30005 et 30006 et que vérifier ?"
    rows = "30005 — X [C1].\n30005 — Y [C2].\n30006 — Z [C3]."
    assert not model.complete_answer(q, rows)
    assert not model.complete_answer(q, rows + "\n30006 — W [C4].")
    assert model.complete.call_count == 2
    assert json.loads(model.complete.call_args.args[0])["question"] == q


def test_ordinal_definition_uses_displayed_subject_and_new_evidence():
    from app.dialogue import Memory
    from app.generation import Evidence, GroundedAnswerGenerator
    from app.services.orchestrator import select_tool

    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(
        side_effect=[
            ('{"tool":"diagnose","reference":"ordinal","position":3}', 1, 1),
            (
                '{"claims":[{"source":"C1","phrase":"Le destinataire ne peut pas recevoir le message."}]}',
                1,
                2,
            ),
            ("YES", 1, 1),
            ("COMPLETE", 1, 1),
        ]
    )
    chat = WorkerRequest(
        prompt="Et le troisième, ça veut dire quoi ?",
        history=[
            Memory(
                prompt="Catalogue",
                codes=["30001", "30002", "30006"],
                reply="historique sans preuve",
            )
        ],
    )
    plan, route = select_tool(chat, model)
    assert plan.reference == "ordinal" and route.codes == ["30006"]
    question = chat.prompt + " " + route.codes[0]
    evidence = [
        Evidence.from_hit(dict(id=k, payload=p), 1)
        for k, p in verified_passages().items()
        if p["code"] == route.codes[0] and p["section"] == "Description" and not p["offset"]
    ]
    raw = model.generate(question, evidence)
    data = json.loads(model.complete.call_args.args[0])
    assert (
        data["passages"][0]["text"] == evidence[0].content
        and data["passages"][0]["code"] == "30006"
    )
    assert "historique" not in str(data)
    result = GroundedAnswerGenerator(model).validate(question, evidence, raw)
    assert result.status == "answered" and result.citations[0]["code"] == "30006"


def test_only_model_bound_ordinal_is_resolved_within_the_visible_page():
    from app.dialogue import Memory
    from app.services.orchestrator import select_tool

    model = Mock(last_finish_reason="stop")
    previous = Memory(prompt="Catalogue", codes=["30003", "30007", "30005"], cursor=8)
    chat = WorkerRequest(prompt="Et le troisième ?", history=[previous])
    model.complete.return_value = ('{"tool":"clarify"}', 1, 1)
    assert select_tool(chat, model)[1].tool == "clarify"
    for position in (3, 4):
        model.complete.return_value = (
            json.dumps(dict(tool="diagnose", reference="ordinal", position=position)),
            1,
            1,
        )
        _, route = select_tool(chat, model)
        if position == 3:
            assert route.codes == ["30005"]
        else:
            assert route.reason == "ambiguous"


@pytest.mark.asyncio
async def test_questions_do_not_force_section_preferences_against_model_scores():
    from app.catalogue import catalogue
    from app.services.orchestrator import select_tool
    from app.services.rag_engine import rank

    model = Mock(last_finish_reason="stop")
    model.complete.return_value = ('{"tool":"lookup","topic":"meaning"}', 1, 1)
    registry = verified_passages()
    for code in catalogue():
        prompt = f"Que signifie le code {code} et quelles vérifications sont documentées ?"
        plan, route = select_tool(WorkerRequest(prompt=prompt), model)
        assert route.codes == [code] and route.tool == "diagnose"
        assert plan.topic == "meaning"
        assert select_tool(WorkerRequest(prompt=prompt, top_k=1), model)[1].tool == "diagnose"
        hits = [
            dict(id=pid, payload=p, dense_score=0.5, bm25_score=1, rrf_score=0.02)
            for pid, p in registry.items()
            if p["code"] == code
        ]
        scorer = Mock()
        scorer.score.return_value = [h["payload"]["offset"] for h in hits[:20]]
        evidence, trace = await rank(prompt, hits, [code], 2, scorer)
        expected = sorted((h["payload"]["offset"] for h in hits[:20]), reverse=True)[:2]
        assert [e.offset for e in evidence] == expected
        assert sum(bool(r["selected"]) for r in trace) == 2


@pytest.mark.parametrize("accept", [True, False])
def test_single_code_check_is_cited_and_still_needs_support(accept):
    from app.generation import Evidence
    from app.services.rag_engine import generate

    question = "Que signifie le code 30024 et quelles vérifications sont documentées ?"
    evidence = []
    for pid, p in verified_passages().items():
        if p["code"] == "30024" and p["section"] != "Possible causes" and p["offset"] == 0:
            evidence.append(Evidence.from_hit(dict(id=pid, payload=p), len(evidence) + 1))
    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    excerpts = []

    def complete(data, limit, system=None, *, emit=None):
        item = json.loads(data)
        if "answer" in item and accept:
            return "COMPLETE", 1, 2
        if "passages" not in item:
            return ("YES" if accept else "NO"), 1, 2
        assert [r["text"] for r in item["passages"]] == [e.content for e in evidence]
        excerpts.extend(item["passages"])
        return (
            json.dumps(
                {
                    "claims": [
                        {
                            "source": e.citation_id,
                            "phrase": (
                                "Vérifiez le type d’expéditeur."
                                if e.section == "Possible solutions"
                                else "Le numéro est inactif chez cet opérateur."
                            ),
                        }
                        for e in evidence
                    ]
                }
            ),
            1,
            2,
        )

    model.complete = complete
    result, *_ = generate(question, evidence, model, True)
    if accept:
        assert result.status == "answered" and len(excerpts) == 2
        assert "cet opérateur" in result.answer
        assert {c["section"] for c in result.citations} == {"Description", "Possible solutions"}
    else:
        assert result.abstention_reason == "unsupported_claim" and not result.citations


@pytest.mark.parametrize(
    "source,claim",
    [
        (
            "Confirm which sender type you use for this destination.",
            "Vérifiez le type de destinataire.",
        ),
        ("Verify the recipient.", "Vérifiez l’expéditeur."),
        (
            "Confirm the sender type and contact the recipient.",
            "Vérifiez le type du destinataire et contactez l’expéditeur.",
        ),
    ],
)
def test_role_changes_are_evaluated_by_the_semantic_judge(source, claim):
    model = object.__new__(ConversationalModel)
    from app.generation import Evidence

    model.complete = Mock(return_value=("NO", 1, 2))
    model.last_finish_reason = "stop"
    e = Evidence("C1", "id", "30005", "url", "Title", "Section", source)
    assert not model.supports("Quel contrôle ?", claim, [e])
    checked = json.loads(model.complete.call_args.args[0])
    assert checked["claim"] == claim and checked["evidence"][0]["text"] == source
