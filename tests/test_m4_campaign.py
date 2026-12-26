import json
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from app.generation import Evidence
from scripts.m4_legacy import GroundedAnswerGenerator, NativeInstruct
from scripts.m4_hosted import OpenAIProposer, require_openai
from app.retrieval.corpus import digest
from scripts import m4_hosted_compare as comparison
from scripts.m4_grounded_eval import answer_trace, evidence_hash
from scripts.ragas_eval import build_judge


def frozen_fixture(tmp_path):
    cases = [{"id": "one", "question": "Que signifie le code 30003 ?", "reference": "SENTINEL"}]
    evidence = [
        dict(
            citation_id=f"C{i}",
            passage_id=str(i),
            code="30003",
            source="https://www.twilio.com/docs/api/errors/30003",
            title="Unreachable",
            section="Description",
            content=f"Passage number {i}.",
            score=0.5,
            offset=0,
            sentence_aligned=True,
        )
        for i in range(1, 6)
    ]
    row = {
        "id": "one",
        "question": cases[0]["question"],
        "evidence": evidence,
        "contexts": [e["content"] for e in evidence],
        "retrieved_codes": ["30003"] * 5,
        "answer": "B PREDICTION SENTINEL",
    }
    doc = {
        "configuration": "B",
        "retrieval": "rrf",
        "reranker": None,
        "generation_model": NativeInstruct.qwen_4b,
        "evidence_status": "blind_predictions",
        "questions_sha256": digest(cases),
        "evidence_sha256": evidence_hash([row]),
        "traces": [row],
    }
    source, dataset = tmp_path / "b", tmp_path / "cases"
    source.write_text(json.dumps(doc))
    dataset.write_text(json.dumps(cases))
    return source, dataset, doc


@pytest.mark.parametrize("problem", ["mode", "text", "order", "question", "duplicate", "score"])
def test_frozen_receipt_rejects_wrong_inputs(tmp_path, problem):
    source, dataset, doc = frozen_fixture(tmp_path)
    row = doc["traces"][0]
    if problem == "mode":
        doc["configuration"] = "C"
    if problem == "text":
        row["evidence"][0]["content"] += "changed"
    if problem == "order":
        row["evidence"].reverse()
    if problem == "question":
        row["question"] += "?"
    if problem == "duplicate":
        row["evidence"][1]["passage_id"] = row["evidence"][0]["passage_id"]
        doc["evidence_sha256"] = evidence_hash(doc["traces"])
    if problem == "score":
        row["evidence"][0]["score"] = None
        doc["evidence_sha256"] = evidence_hash(doc["traces"])
    source.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        comparison.load_frozen(source, json.loads(dataset.read_text()))


def test_hosted_comparison_uses_only_b_inputs_with_mocked_model(tmp_path, monkeypatch):
    source, dataset, doc = frozen_fixture(tmp_path)
    output = tmp_path / "d"
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    monkeypatch.delenv("CI", raising=False)
    with (
        patch.object(comparison, "OpenAIProposer") as hosted,
        patch.object(comparison, "NativeInstruct") as native,
    ):
        native.qwen_4b = NativeInstruct.qwen_4b
        native.return_value.supports.return_value = True
        with pytest.raises(ValueError, match="allow-openai"):
            comparison.run(source, dataset, output, "mock")
        native.assert_not_called()
        hosted.assert_not_called()
        model = hosted.return_value
        model.generate_with_timings.return_value = ("Le code 30003 indique un incident [C1].", 2, 5)
        model.raw_output = []
        comparison.run(source, dataset, output, "mock", allow_openai=True)
        q, evidence = model.generate_with_timings.call_args.args
        assert q == doc["traces"][0]["question"]
        assert [e.__dict__ for e in evidence] == doc["traces"][0]["evidence"]
        assert "SENTINEL" not in str(model.generate_with_timings.call_args)
        assert hosted.call_count == 1
    receipt = json.loads(output.read_text())
    assert receipt["configuration"] == "D"
    assert receipt["evidence_sha256"] == doc["evidence_sha256"]
    assert receipt["traces"][0]["status"] == "answered"
    assert "synthetic-test-key" not in output.read_text()


def test_hosted_credentials_alone_never_enable_clients(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    with pytest.raises(ValueError, match="allow-openai"):
        OpenAIProposer("mock", allow_openai=False)
    with pytest.raises(ValueError, match="allow-openai"):
        build_judge(openai_model="mock")
    monkeypatch.setenv("CI", "true")
    with pytest.raises(ValueError, match="CI"):
        require_openai(True, "mock")


def test_hosted_stream_tracks_first_content_and_finish():
    generator = OpenAIProposer.__new__(OpenAIProposer)
    generator.client = Mock()
    generator.model_name = "mock"
    events = [
        SimpleNamespace(type="response.output_text.delta", delta=s) for s in ("", "abon", "né")
    ]
    events.append(SimpleNamespace(type="response.completed"))
    generator.client.responses.create.return_value = nullcontext(events)
    text, first, elapsed = generator.complete("public evidence", 240, "French")
    assert text == "abonné" and 0 <= first <= elapsed
    assert generator.last_finish_reason == "stop"
    args = generator.client.responses.create.call_args.kwargs
    assert args["stream"] and args["store"] is False


def test_repair_cannot_bypass_grounding_or_relevance():
    model = Mock()
    model.raw_output = []
    model.retryable_output = True
    model.generate_with_timings.side_effect = [
        ("[ABSTAIN]", 1, 2),
        ("Le code 30003 est confirmé [C9].", 1, 2),
    ]
    item = Evidence("C1", "p1", "30003", "url", "Error", "Description", "Handset unreachable.")
    validator = GroundedAnswerGenerator(model)
    row = answer_trace("x", "Que signifie 30003 ?", [item], model, validator, repair=True)
    assert row["status"] == "abstained" and "citation" in row["abstention_reason"]
    assert len(row["attempts"]) == 2 and row["timing_ms"]["generation"] == 4
    assert model.generate_with_timings.call_args.args[1] == [item]
    blocked = answer_trace("y", "Qui a gagné la coupe ?", [item], model, validator, repair=True)
    assert not blocked["attempts"] and model.generate_with_timings.call_count == 2


def test_interrupted_hosted_stream_fails_the_run():
    generator = OpenAIProposer.__new__(OpenAIProposer)
    generator.client = Mock()
    generator.model_name = "mock"
    generator.client.responses.create.return_value = nullcontext(
        [SimpleNamespace(type="response.output_text.delta", delta="partial")]
    )
    with pytest.raises(RuntimeError, match="terminal event"):
        generator.complete("test", 240)


def test_independent_ragas_uses_explicit_judge_and_local_embeddings(monkeypatch):
    # Exercise wiring without installing the optional ML stack or opening a socket.
    import sys

    class Wrapper:
        def __init__(self, backend):
            self.backend = backend

    chat = Mock()
    for module, exports in {
        "langchain_openai": {"ChatOpenAI": chat},
        "langchain_core.embeddings": {"Embeddings": object},
        "langchain_core.messages": {"SystemMessage": Mock()},
        "langchain_core.prompt_values": {"ChatPromptValue": Mock()},
        "ragas.embeddings": {"LangchainEmbeddingsWrapper": Wrapper},
        "ragas.llms": {"LangchainLLMWrapper": Wrapper},
    }.items():
        monkeypatch.setitem(sys.modules, module, SimpleNamespace(**exports))
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    with patch("app.retrieval.encoder.Encoder") as encoder:
        judge, embeddings, model, embedding_name = build_judge(
            openai_model="mock-judge", allow_openai=True
        )
        assert judge.backend is chat.return_value
        args = chat.call_args.kwargs
        assert args["base_url"] == "https://api.openai.com/v1"
        assert args["model"] == model == "mock-judge" and args["max_retries"] == 0
        assert embedding_name == "Xenova/multilingual-e5-small"
        embeddings.backend.embed_query("exemple")
        encoder.return_value.encode.assert_called_once_with(["exemple"], "query")


@pytest.mark.parametrize(
    "passage,claim,expected",
    [
        ("The network is congested.", "Surveillez le trafic de l’opérateur", "abstained"),
        ("Check the sender type.", "Le réseau est peut-être saturé", "abstained"),
        ("Check the sender type.", "Vérifiez le type d’expéditeur", "answered"),
    ],
)
def test_requested_check_requires_an_action_in_answer_and_evidence(passage, claim, expected):
    model = Mock()
    model.supports.return_value = True
    item = Evidence("C1", "p", "30003", "url", "Incident", "Description", passage)
    result = GroundedAnswerGenerator(model).validate(
        "Que vérifier pour le code 30003 ?", [item], f"Pour le code 30003, {claim} [C1]."
    )
    assert result.status == expected


def test_optional_sdks_use_mock_http_transport(monkeypatch):
    monkeypatch.setenv("RAGAS_DO_NOT_TRACK", "true")
    pytest.importorskip("openai")
    pytest.importorskip("langdetect")
    pytest.importorskip("ragas")
    import httpx

    calls = []

    def serve(request):
        calls.append((request.url.path, json.loads(request.content)["model"]))
        if request.url.path == "/v1/responses":
            events = [
                {"type": "response.output_text.delta", "delta": "bonjour"},
                {"type": "response.completed", "response": {"status": "completed"}},
            ]
            body = "".join("data: " + json.dumps(e) + "\n\n" for e in events)
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=body)
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(
            200,
            json={
                "id": "mock",
                "model": "mock-judge",
                "created": 0,
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": '{"verdict":1}'},
                    }
                ],
            },
        )

    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    transport = httpx.MockTransport(serve)
    with (
        patch.object(
            httpx.HTTPTransport, "handle_request", lambda self, req: transport.handle_request(req)
        ),
        patch("app.retrieval.encoder.Encoder"),
    ):
        model = OpenAIProposer("mock-generator", allow_openai=True)
        text, first, total = model.complete("test", 20, "French")
        assert text == "bonjour" and 0 <= first <= total
        judge, _, _, _ = build_judge(openai_model="mock-judge", allow_openai=True)
        assert json.loads(judge.langchain_llm.invoke("test").content) == {"verdict": 1}
    assert calls == [("/v1/responses", "mock-generator"), ("/v1/chat/completions", "mock-judge")]


def test_quality_sheet_recalculates_denominators_and_rejects_unmatched_report(tmp_path):
    import hashlib

    from scripts.m4_evaluation_sheet import CONTEXT_METRICS, METRICS, quality_line

    receipt = tmp_path / "trace"
    receipt.write_text("synthetic receipt")
    report = tmp_path / "result"
    outcomes = {"answered": ["one", "two"], "missed": ["three"]}
    records = {
        "trace_receipt_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
        "outcomes": outcomes,
        "scores": {
            "one": dict.fromkeys(METRICS, 0.5),
            "two": dict.fromkeys(METRICS),
            "three": dict.fromkeys(CONTEXT_METRICS),
        },
        "llm_model": "mock judge",
        "metrics": {
            m: {"scored": 1, "eligible": 3 if m in CONTEXT_METRICS else 2, "mean": 0.5}
            for m in METRICS
        },
    }
    report.write_text(json.dumps(records))
    line = quality_line("A", receipt, report, outcomes)
    assert line.count("0.500 (1/2)") == line.count("0.500 (1/3)") == 2
    records["metrics"]["context_recall"]["mean"] = 1.0
    report.write_text(json.dumps(records))
    with pytest.raises(ValueError, match="summary mismatch"):
        quality_line("A", receipt, report, outcomes)
    receipt.write_text("different run")
    with pytest.raises(ValueError, match="does not match"):
        quality_line("A", receipt, report, outcomes)


def test_ragas_rejects_tampered_evidence_on_an_abstention(tmp_path):
    from scripts.ragas_eval import load_traces

    source, dataset, doc = frozen_fixture(tmp_path)
    row = doc["traces"][0]
    row.update(status="abstained", citations=[], abstention_reason="insufficient_relevance")
    row["evidence"][0]["content"] = "unrelated"
    source.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        load_traces(source, json.loads(dataset.read_text()))


def test_saved_local_configurations_reproduce_evaluation_sheet():
    from pathlib import Path

    from app.retrieval.corpus import DATA
    from scripts.m4_evaluation_sheet import render

    docs = Path(__file__).resolve().parents[1] / "docs"
    paths = {m: docs / "benchmarks" / f"m4_confirm_{m}.json" for m in "ABCS"}
    cases = json.loads((DATA / "benchmark_candidates.json").read_text())
    assert render(cases, paths) == (docs / "testing/M4.md").read_text()
    for mode, path in paths.items():
        doc = json.loads(path.read_text())
        assert doc["generation_model"] == NativeInstruct.qwen_4b
        assert doc["points"] == 239
        for row in doc["traces"]:
            clocks = row["timing_ms"]
            assert bool(clocks["bm25"]) == (mode != "A")
            assert bool(clocks["reranking"]) == (mode in "CS")
            first = clocks["request_first_token"]
            assert first is None or 0 <= first <= clocks["complete_response"]
    inputs, _, frozen = comparison.load_frozen(paths["B"], cases)
    assert len(inputs) == 30 and frozen == json.loads(paths["B"].read_text())["evidence_sha256"]


def test_rejected_factual_claim_is_terminal_even_with_retry_enabled():
    model = Mock()
    model.raw_output = []
    model.generate_with_timings.return_value = ("Le code 30003 confirme une panne [C1].", 1, 3)
    model.supports.return_value = False
    item = Evidence(
        "C1", "p", "30003", "url", "Unreachable handset", "Description", "Handset unreachable."
    )
    result = answer_trace(
        "test", "Que signifie 30003 ?", [item], model, GroundedAnswerGenerator(model), repair=True
    )
    assert result["abstention_reason"] == "unsupported_claim"
    model.generate_with_timings.assert_called_once()


@pytest.mark.parametrize("raw", ['{"claims":[]}', "[]", "[ABSTAIN]"])
def test_explicit_native_abstention_is_final(raw):
    model = NativeInstruct.__new__(NativeInstruct)
    model.last_finish_reason = "stop"
    model.complete = Mock(return_value=(raw, 1, 2))
    item = Evidence("C1", "p", "30003", "url", "Unreachable", "Description", "Handset unreachable.")
    result = answer_trace(
        "t", "Que signifie 30003 ?", [item], model, GroundedAnswerGenerator(model), repair=True
    )
    assert result["status"] == "abstained" and not model.retryable_output
    model.complete.assert_called_once()
