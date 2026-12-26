"""Exercise adapter contracts without weights, remote inference or real credentials."""

import socket
import sys
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import httpx
import pytest
from pytest_socket import SocketBlockedError

from scripts.legacy_chat import ChatInstruct
from app.generation import Evidence
from scripts.m4_legacy import NativeInstruct
from scripts.m4_hosted import OpenAIProposer
from app.retrieval import encoder, hybrid


def test_network_guard_blocks_inet_sockets():
    with pytest.raises(SocketBlockedError):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM):
            pytest.fail("Network access enabled")


@pytest.mark.parametrize("reason", ["stop", "length"])
def test_native_chat_preserves_guidance_and_rejects_partial_claims(reason):
    runtime, tokenizer = Mock(), Mock()
    runtime.load.return_value = ("model", tokenizer)
    runtime.stream_generate.return_value = [
        SimpleNamespace(text="", finish_reason=None),
        SimpleNamespace(text='{"claims":[{"source":"C1",', finish_reason=None),
        SimpleNamespace(text='"phrase":"Le message est rejeté."}]}', finish_reason=reason),
    ]
    item = Evidence("C1", "p1", "30101", "url", "Error", "Description", "The message is rejected.")
    with (
        patch.dict(sys.modules, {"mlx_lm": runtime, "langdetect": Mock()}),
        patch.object(NativeInstruct, "french_claim", return_value=True),
    ):
        model = ChatInstruct()
        text, first, total = model.generate_with_timings(
            "Que signifie 30101 ?", [item], guidance=" Garder les conditions."
        )
    runtime.load.assert_called_once_with(model.qwen_4b, revision=model.revisions[model.qwen_4b])
    messages = tokenizer.apply_chat_template.call_args.args[0]
    assert "Garder les conditions." in messages[0]["content"]
    assert "Description" in messages[0]["content"]
    assert item.content in messages[1]["content"]
    assert 0 <= first <= total
    if reason == "length":
        assert text == "[ABSTAIN]" and model.retryable_output
    else:
        assert "30101" in text and "[C1]" in text and not model.retryable_output


@pytest.mark.parametrize(
    "event,reason",
    [
        ("response.refusal.delta", "refusal"),
        ("response.incomplete", "length"),
        ("response.failed", None),
    ],
)
def test_hosted_failure_is_never_a_success(monkeypatch, event, reason):
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")
    sdk = Mock()
    client = sdk.OpenAI.return_value
    stream = [
        SimpleNamespace(
            type=event,
            response=SimpleNamespace(
                incomplete_details=SimpleNamespace(reason="max_output_tokens")
            ),
        )
    ]
    if reason == "refusal":
        stream.append(SimpleNamespace(type="response.completed"))
    client.responses.create.return_value = nullcontext(stream)
    with (
        patch.dict(sys.modules, {"openai": sdk, "langdetect": Mock()}),
        patch("scripts.m4_hosted.httpx.Client"),
    ):
        model = OpenAIProposer("mock", allow_openai=True)
        assert sdk.OpenAI.call_args.kwargs["max_retries"] == 0
        if reason is None:
            with pytest.raises(RuntimeError, match="generation failed"):
                model.complete("test", 20)
        else:
            text, first, _ = model.complete("test", 20)
            assert text == "" and first is None
        assert model.last_finish_reason == reason


def test_model_cache_only_publishes_complete_download(tmp_path, monkeypatch):
    monkeypatch.setattr(encoder, "CACHE", tmp_path)
    response = Mock()
    response.iter_bytes.return_value = [b"first", b"second"]
    failure = httpx.ReadTimeout("timeout")
    with (
        patch.object(
            encoder.httpx, "stream", side_effect=[failure, failure, nullcontext(response)]
        ) as stream,
        patch.object(encoder.time, "sleep") as delay,
    ):
        path = encoder.download("onnx/weights")
        assert path.read_bytes() == b"firstsecond"
        assert encoder.download("onnx/weights") == path
        assert encoder.REVISION in stream.call_args.args[1]
        assert stream.call_count == 3
        assert delay.call_args_list == [call(1), call(2)]
    with (
        patch.object(encoder.httpx, "stream", side_effect=failure),
        patch.object(encoder.time, "sleep"),
    ):
        with pytest.raises(RuntimeError, match="ReadTimeout"):
            encoder.download("broken")
        assert not (tmp_path / encoder.REVISION / "broken").exists()


def test_cross_encoder_scores_match_input_order_and_cardinality(monkeypatch, tmp_path):
    monkeypatch.setenv("HF_HOME", str(tmp_path))
    torch, transformers = Mock(), Mock()
    torch.inference_mode.return_value = nullcontext()
    tokenizer = transformers.AutoTokenizer.from_pretrained.return_value
    tokenizer.return_value = {"input_ids": [1, 2]}
    model = transformers.AutoModelForSequenceClassification.from_pretrained.return_value
    model.return_value.logits.reshape.side_effect = [[0.2, 0.7], [0.1]]
    hits = [
        {"id": s, "rrf_score": 0.01, "payload": {"title": "SMS", "section": "Causes", "content": s}}
        for s in ("a", "b")
    ]
    with patch.dict(sys.modules, {"torch": torch, "transformers": transformers}):
        ranker = hybrid.CrossEncoder()
        ranked = hybrid.rerank("question", hits, ranker)
        assert tokenizer.call_args.args[0] == [
            ("question", "SMS | Causes\na"),
            ("question", "SMS | Causes\nb"),
        ]
        assert [h["id"] for h in ranked] == ["b", "a"]
        with pytest.raises(ValueError, match="different number"):
            hybrid.rerank("question", hits, ranker)
