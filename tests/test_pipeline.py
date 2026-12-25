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

            item = json.loads(data)
            assert item["excerpt"] and item["code"] in ("30003", "30007")
            text = (
                "Vérifiez les conditions."
                if "direct instruction" in system
                else "Le diagnostic est documenté."
            )
            emit(text)
            generated.append(text)
            return text, 1, 2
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
    assert len(generated) == 4
    assert capsys.readouterr().out.count("delta ") == 8
    reranker.score.assert_called_once()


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
    import json
    from app.services.orchestrator import select_tool
    from app.catalogue import catalogue

    model = Mock(last_finish_reason="stop")
    model.complete.return_value = (json.dumps(dict(tool=tool, category=category)), 1, 1)
    _, route = select_tool(WorkerRequest(prompt=prompt), model)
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
    model.complete.return_value = ('{"tool":"clarify"}', 1, 1)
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
    model.topic = "meaning"
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=(bad_output, 2, 3))
    rows = [
        Evidence.from_hit(dict(id=k, payload=p), i)
        for i, (k, p) in enumerate(verified_passages().items(), 1)
        if p["code"] in ("30005", "30006") and p["section"] == "Description" and not p["offset"]
    ]
    assert model.generate("30005 vs 30006", rows) == "[ABSTAIN]"
    model.complete.assert_called_once()


def test_comparison_requires_complete_and_semantically_verified_rows():
    model = object.__new__(ConversationalModel)
    model.topic = "both"
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=("NO", 1, 1))
    q = "Quelle différence entre 30005 et 30006 et que vérifier ?"
    rows = "30005 — X [C1].\n30005 — Y [C2].\n30006 — Z [C3]."
    assert not model.complete_comparison(q, rows)
    model.complete.assert_not_called()
    assert not model.complete_comparison(q, rows + "\n30006 — W [C4].")
    model.complete.assert_called_once()


def test_ordinal_definition_uses_displayed_subject_and_new_evidence():
    import json
    from app.dialogue import Memory
    from app.generation import Evidence, GroundedAnswerGenerator
    from app.services.orchestrator import select_tool

    model = object.__new__(ConversationalModel)
    model.last_finish_reason = "stop"
    model.complete = Mock(
        side_effect=[
            ('{"tool":"diagnose","reference":"ordinal","position":3}', 1, 1),
            ("Le destinataire ne peut pas recevoir le message.", 1, 2),
            ("YES", 1, 1),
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
    assert plan.topic == "meaning" and route.codes == ["30006"]
    model.topic = plan.topic
    question = chat.prompt + " " + route.codes[0]
    evidence = [
        Evidence.from_hit(dict(id=k, payload=p), 1)
        for k, p in verified_passages().items()
        if p["code"] == route.codes[0] and p["section"] == "Description" and not p["offset"]
    ]
    raw = model.generate(question, evidence)
    data = json.loads(model.complete.call_args.args[0])
    assert data["excerpt"] in evidence[0].content and data["code"] == "30006"
    assert "historique" not in str(data)
    result = GroundedAnswerGenerator(model).validate(question, evidence, raw)
    assert result.status == "answered" and result.citations[0]["code"] == "30006"


def test_ordinal_is_bound_to_visible_page_when_model_omits_it():
    from app.dialogue import Memory
    from app.services.memory import list_position
    from app.services.orchestrator import select_tool

    model = Mock(last_finish_reason="stop")
    model.complete.return_value = ('{"tool":"diagnose"}', 1, 1)
    previous = Memory(prompt="Catalogue", codes=["30005", "30003", "30007"], cursor=8)
    chat = WorkerRequest(prompt="Et le troisième, ça veut dire quoi ?", history=[previous])
    plan, route = select_tool(chat, model)
    assert plan.topic == "meaning" and route.codes == ["30007"]
    assert (
        select_tool(chat.model_copy(update={"prompt": "Explain the fourth."}), model)[1].reason
        == "ambiguous"
    )
    assert list_position("Quelle est la première vérification ?") is None
    assert list_position("Compare the first and the second.") is None


@pytest.mark.asyncio
async def test_catalogue_questions_reserve_meaning_and_checks_under_adverse_ranking():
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
        assert plan.topic == "both"
        assert select_tool(WorkerRequest(prompt=prompt, top_k=1), model)[1].reason == "budget"
        hits = [
            dict(id=pid, payload=p, dense_score=0.5, bm25_score=1, rrf_score=0.02)
            for pid, p in registry.items()
            if p["code"] == code
        ]
        scorer = Mock()
        scorer.score.return_value = [h["payload"]["offset"] for h in hits[:20]]
        sections = ("Possible solutions", "Description")
        evidence, trace = await rank(prompt, hits, [code], sections, 2, scorer)
        assert {e.section for e in evidence} == set(sections)
        assert all(e.offset == 0 for e in evidence), code
        assert sum(bool(r["selected"]) for r in trace) == 2


@pytest.mark.parametrize("accept", [True, False])
def test_single_code_check_is_cited_and_still_needs_support(accept):
    import json
    from app.generation import Evidence
    from app.services.rag_engine import generate

    question = "Que signifie le code 30024 et quelles vérifications sont documentées ?"
    evidence = []
    for pid, p in verified_passages().items():
        if p["code"] == "30024" and p["section"] != "Possible causes" and p["offset"] == 0:
            evidence.append(Evidence.from_hit(dict(id=pid, payload=p), len(evidence) + 1))
    model = object.__new__(ConversationalModel)
    model.topic = "both"
    model.last_finish_reason = "stop"
    excerpts = []

    def complete(data, limit, system=None, *, emit=None):
        if system is None:
            return ("YES" if accept else "NO"), 1, 2
        item = json.loads(data)
        excerpts.append(item["excerpt"])
        if "direct instruction" in system:
            assert item["excerpt"].startswith("Confirm which sender type")
            assert item["excerpt"].endswith("production traffic.")
            return "Vérifiez le type d’expéditeur et terminez son enregistrement.", 1, 2
        assert "pre-registered numeric sender" in item["excerpt"]
        return "Cet erreur indique que l’expéditeur numérisé est inactif chez ce carrier.", 1, 2

    model.complete = complete
    result, *_ = generate(question, evidence, model, True, True)
    if accept:
        assert result.status == "answered" and len(excerpts) == 2
        assert "Cette erreur" in result.answer and "expéditeur numérique" in result.answer
        assert "ce opérateur" not in result.answer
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
def test_sender_recipient_reversal_is_rejected_before_model_grading(source, claim):
    model = object.__new__(ConversationalModel)
    model.complete = Mock()
    assert not model.supports("Quel contrôle ?", claim, [Mock(content=source)])
    model.complete.assert_not_called()
