import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.catalogue import catalogue
from app.schemas.chat import Answer, ChatRequest, WorkerRequest, tool_result
from app.dialogue import Memory, Plan, numbers, plan_turn, redact, resolve
from app.repositories.history import History
from app.retrieval.index import passages
from scripts import chat_worker as worker


def ask(prompt, tool="lookup", history=(), filters=None, top_k=5, **options):
    chat = ChatRequest(prompt=prompt, filters=filters or {}, top_k=top_k)
    route = resolve(chat, Plan(tool=tool, **options), list(history))
    # Controlled service text for transport/route contracts. Generation is tested separately.
    text = "TelecomCopilot sans accès " + " ".join(route.missing)
    return tool_result(route, 0, text.strip() if tool != "outside" else None)


def test_lookup_uses_verified_openings_and_never_fabricates_a_score():
    for code, entry in catalogue().items():
        result = ask(code)
        assert result.status == "answered"
        assert result.citations[0].content == entry["excerpt"]
        assert result.citations[0].score is None
        assert code in result.answer
    row = ask("30003 vs 30007")
    assert [c.code for c in row.citations] == ["30003", "30007"]
    for field in ("title", "content", "code", "passage_id", "section", "source", "score"):
        data = row.model_dump()
        data["citations"][0][field] = (
            data["citations"][1][field]
            if field not in ("section", "score")
            else ("Other" if field == "section" else 1)
        )
        with pytest.raises(ValidationError):
            Answer.model_validate(data)
    with pytest.raises(ValidationError):
        Answer.model_validate({**row.model_dump(), "answer": "Autre explication [C1]."})


def test_partial_unknown_and_capabilities():
    for code in ["444", "30000", "21610"]:
        row = ask(f"is there code {code}?")
        assert row.status == "guidance" and code in row.answer
        assert "n’existe" not in row.answer and not row.citations
        assert row.route.missing == [code]
    row = ask("Compare 30003 et 444")
    assert row.status == "partial" and "444" in row.notice and "30003" in row.answer
    with pytest.raises(ValidationError):
        Answer.model_validate({**row.model_dump(), "notice": None})
    with pytest.raises(ValidationError):
        Answer.model_validate({**row.model_dump(), "status": "answered"})
    intro = ask("whats ur name?", "help")
    assert "TelecomCopilot" in intro.answer and intro.route.tool == "help"
    assert "sans accès" in ask("Envoie ce SMS", "unavailable").answer
    assert ask("fais un café", "outside").status == "abstained"
    with pytest.raises(ValidationError):
        Answer.model_validate({**intro.model_dump(), "answer": "OK, message envoyé."})


def test_memory_followup_correction_and_unresolved_ordinal():
    history = [Memory(prompt="30003 vs 30007", codes=["30003", "30007"])]
    for ref, code in [("second", "30007"), ("first", "30003"), ("last", "30007")]:
        assert ask("Celui-là ?", history=history, reference=ref).route.codes == [code]
    assert ask("et ça ?", history=history, reference="one").route.reason == "ambiguous"
    assert ask("le second", reference="second").route.reason == "ambiguous"
    assert ask("en fait 30005", history=history, reference="one").route.codes == ["30005"]
    assert ask("les deux", history=history, reference="all").route.codes == history[0].codes
    assert ask("enfin 30003 et 30005", history=history, reference="all").route.codes == [
        "30003",
        "30005",
    ]
    assert ask("et alors ?", "clarify").route.reason == "unclear"
    assert ask("le code", filters={"code": "30003"}).route.codes == ["30003"]
    assert ask("30003", "diagnose", topic="meaning").route.tool == "lookup"


def test_paging_filters_and_limits():
    row = ask("quelle sont les erreur et leur difnision?", "catalogue")
    seen = []
    while row.route.tool == "catalogue":
        seen.extend(row.route.codes)
        memory = Memory(prompt="suite", codes=row.route.codes, cursor=row.route.cursor)
        row = ask("encore", "next", [memory])
    assert row.route.reason == "end" and seen == list(catalogue())
    assert ask("plus", "next").route.reason == "ambiguous"
    assert ask("liste", "catalogue", category="compte").route.category == "compte"
    assert ask("30003 vs 30007", top_k=1).route.reason == "budget"
    assert resolve(
        ChatRequest(prompt="30003 vs 30007", top_k=2), Plan(tool="diagnose", topic="both"), []
    ).codes == ["30003", "30007"]
    assert ask(" / ".join(catalogue())).route.reason == "budget"
    assert ask("30003", filters={"code": "30005"}).route.reason == "filter"
    assert ask("30003", filters={"category": "compte"}).route.reason == "filter"
    assert (
        ask(
            "liste", "catalogue", filters={"category": "compte"}, category="destination"
        ).route.reason
        == "filter"
    )
    assert ask("liste", "catalogue", filters={"code": "30000"}).route.reason == "filter"


def test_masking_and_volumes():
    value = "30003 30007"
    assert redact(value) == value
    for token in ["+216 22 123 456", "SM" + "f" * 32, "password=hello", "a@ex.com", "Bearer token"]:
        assert token not in redact("test " + token)
    assert numbers("code 30003 SMS")[0] == ["30003"]
    assert (
        ask("j'ai envoyé 30003 SMS", "diagnose", quantity_spans=["30003 SMS"]).route.reason
        == "quantity"
    )
    assert (
        ask(
            "volume estimé à 30003", "diagnose", quantity_spans=["volume estimé à 30003"]
        ).route.reason
        == "quantity"
    )
    assert ask("500 sms et erreur 30003", quantity_spans=["500 sms"]).route.codes == ["30003"]
    with pytest.raises(ValidationError):
        ChatRequest(prompt="test", history=[])


def test_untrusted_planner_requires_valid_schema_and_cannot_set_codes():
    model = Mock(last_finish_reason="stop")
    model.complete.side_effect = [
        ('{"tool":"lookup","codes":["30003"]}', 1, 2),
        ('{"tool":"diagnose","query":"code 30003"}', 1, 2),
    ]
    result = plan_turn("que faire ?", [], model)
    assert result.tool == "diagnose" and result.query == ""
    assert model.complete.call_count == 2
    model = Mock(last_finish_reason="length")
    model.complete.return_value = ('{"tool":"help"}', 1, 2)
    assert plan_turn("?", [], model).tool == "clarify"
    assert model.complete.call_count == 2
    assert plan_turn("30003 / 30007", [], model).tool == "clarify"


def test_blind_diagnostic_keeps_routing_separate_from_generation(monkeypatch):
    model = Mock(last_finish_reason="stop")
    model.complete.return_value = (
        '{"tool":"diagnose","reference":"second","query":"destinataire"}',
        1,
        2,
    )
    model.generate_with_timings.return_value = ("[ABSTAIN]", 1, 2)
    model.retryable_output = False
    docs = json.loads(Path("deployment/twilio.json").read_text())["documents"]
    hit = next(h for h in passages(docs, 256) if h["payload"]["code"] == "30007")
    hit.update(score=0.01, rrf_score=0.01, dense_score=0.5, bm25_score=2)
    monkeypatch.setattr(worker, "cross_encoder", lambda: Mock(score=lambda *args: [1.0]))
    monkeypatch.setattr(worker, "instruct", lambda: model)
    monkeypatch.setattr(worker, "index_for_turn", AsyncMock(return_value=("local", None)))
    monkeypatch.setattr(worker, "encoder", lambda: Mock(encode=lambda *args: [[1]]))
    fetch = AsyncMock(return_value=[hit])
    monkeypatch.setattr(worker, "retrieve", fetch)
    req = WorkerRequest(
        prompt="Who did that?", history=[Memory(prompt="30003 / 30007", codes=["30003", "30007"])]
    )
    result = asyncio.run(worker.infer(req))
    assert result.status == "abstained" and result.abstention_reason == "generator_abstained"
    assert "destinataire" in fetch.await_args.args[0].prompt
    question = model.generate_with_timings.call_args.args[0]
    assert "30007" in question and "30003" not in question and "destinataire" not in question
    hit["payload"]["content"] = "untrusted replacement"
    with pytest.raises(ValueError, match="Unverified"):
        asyncio.run(worker.infer(req))


def test_session_state_contains_only_displayed_subjects():
    session = uuid4()
    saved = ask("30007 et 30003")
    db = MagicMock()
    conn = db.connect.return_value.__aenter__.return_value
    conn.execute = AsyncMock()
    rows = Mock()
    rows.mappings.return_value = [{"prompt": "a@example.com", "result": saved.model_dump()}]
    conn.execute.return_value = rows
    store = History(db)
    recent = asyncio.run(store.recent(session))
    assert recent[0].codes == ["30007", "30003"] and "@" not in recent[0].prompt
    assert session in conn.execute.await_args.args[0].compile().params.values()
    db.begin.return_value.__aenter__.return_value.execute = AsyncMock()
    asyncio.run(store.remove(session))
    statement = db.begin.return_value.__aenter__.return_value.execute.await_args.args[0]
    assert session in statement.compile().params.values()


def test_cache_tracks_immutable_index(monkeypatch):
    monkeypatch.delenv("CHAT_COLLECTION", raising=False)
    monkeypatch.setattr(worker, "_indexes", {})

    def alias(name):
        return {"aliases": [{"alias_name": "sms_current", "collection_name": name}]}

    with (
        patch(
            "app.retrieval.index.api",
            new=AsyncMock(side_effect=[alias("a"), alias("a"), alias("b"), alias(None)]),
        ),
        patch("app.retrieval.hybrid.BM25.from_qdrant", new=AsyncMock(side_effect=[1, 2])) as load,
    ):
        assert asyncio.run(worker.index_for_turn(None)) == ("a", 1)
        assert asyncio.run(worker.index_for_turn(None)) == ("a", 1)
        assert asyncio.run(worker.index_for_turn(None)) == ("b", 2)
        assert load.await_count == 2
        with pytest.raises(RuntimeError):
            asyncio.run(worker.index_for_turn(None))


@pytest.mark.asyncio
async def test_warm_child_has_one_owner_and_bad_result_retires_it(monkeypatch):
    monkeypatch.setenv("CHAT_KEEP_WARM", "1")
    monkeypatch.setattr(worker, "_idle", [])
    process = MagicMock()
    process.returncode = None
    process.stdin.drain = AsyncMock()
    process.wait = AsyncMock(return_value=0)
    writer = Mock(drain=AsyncMock())
    spawn = AsyncMock(return_value=process)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    for code in ["30003", "30007"]:
        process.stdout.__aiter__.return_value = [ask(code).model_dump_json().encode()]
        await worker.run_job(uuid4(), b"input", writer)
        assert worker._idle == [process]
        assert json.loads(writer.write.call_args.args[0])["route"]["codes"] == [code]
    process.stdout.__aiter__.return_value = [b"{}"]
    with pytest.raises(ValidationError):
        await worker.run_job(uuid4(), b"input", writer)
    process.kill.assert_called_once()
    spawn.assert_awaited_once()
    assert not worker._idle


def test_structured_diagnostic_cannot_forge_an_excerpt():
    from app.catalogue import verified_passages

    row = ask("30003").model_dump()
    row["route"]["tool"] = "diagnose"
    source = row["citations"][0]
    source["content"] = verified_passages()[str(source["passage_id"])]["content"]
    source["score"] = 0.75
    Answer.model_validate(row)
    source["content"] += " An invented fact."
    with pytest.raises(ValidationError, match="Unknown diagnostic"):
        Answer.model_validate(row)


def test_requested_action_is_required_even_after_an_unfamiliar_reformulation():
    from app.generation import Evidence, GroundedAnswerGenerator

    evidence = [Evidence("C1", "id", "30003", "", "", "Description", "Handset unavailable.")]
    model = Mock()
    model.supports.return_value = True
    model.complete_answer.return_value = False
    result = GroundedAnswerGenerator(model).validate(
        "Any troubleshooting tips for 30003?",
        evidence,
        "Le téléphone est injoignable pour le code 30003 [C1].",
    )
    assert result.abstention_reason == "incomplete_answer"
    model.complete_answer.assert_called_once()


def test_trial_requires_completed_event_and_matching_saved_citations():
    import httpx
    from scripts.check_dialogue import collect, CONVERSATIONS

    assert len(CONVERSATIONS) == 12
    row = ask("30003").model_dump(mode="json")
    stored = {"session_id": "sample", "request_id": "turn", "result": row}
    frames = [
        ("sources", {"sources": row["citations"]}),
        ("token", {"text": row["answer"]}),
        ("done", {"request_id": "turn"}),
    ]

    def transport(request):
        if request.method == "POST":
            return httpx.Response(
                200,
                text="".join(
                    f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in frames
                ),
            )
        return httpx.Response(200, json=[stored])

    with httpx.Client(base_url="http://test", transport=httpx.MockTransport(transport)) as client:
        assert collect(client, "sample", "30003")["restored"]
        assert not collect(client, "other", "30003")["restored"]
        frames.pop()
        assert not collect(client, "sample", "30003")["restored"]
