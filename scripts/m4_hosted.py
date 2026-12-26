"""Explicit opt-in for benchmark inference at the official OpenAI endpoint."""

import os
import time

import httpx

from scripts.m4_legacy import NativeInstruct

OPENAI_URL = "https://api.openai.com/v1"


def require_openai(allow_openai, model):
    if not allow_openai:
        raise ValueError("Hosted inference requires --allow-openai")
    if os.environ.get("CI", "").lower() not in {"", "0", "false"}:
        raise ValueError("Hosted inference is disabled in CI")
    if not model or not model.strip():
        raise ValueError("Supply an explicit hosted model")
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("OPENAI_API_KEY is required for hosted inference")
    return key


class OpenAIProposer(NativeInstruct):
    """Use the same claim format and prompts as Qwen; verification stays local."""

    def __init__(self, model, *, allow_openai):
        key = require_openai(allow_openai, model)
        from openai import OpenAI
        from langdetect import DetectorFactory

        DetectorFactory.seed = 0
        self.model_name = model
        self.client = OpenAI(
            api_key=key,
            base_url=OPENAI_URL,
            max_retries=0,
            http_client=httpx.Client(trust_env=False, timeout=120),
        )

    def complete(self, prompt, limit, instruction=None, *, emit=None):
        start = time.perf_counter()
        pieces = []
        refused = False
        first = None
        self.last_finish_reason = None
        with self.client.responses.create(
            model=self.model_name,
            input=prompt,
            instructions=instruction,
            max_output_tokens=limit,
            stream=True,
            store=False,
        ) as stream:
            for event in stream:
                if event.type == "response.output_text.delta" and event.delta:
                    if first is None:
                        first = (time.perf_counter() - start) * 1000
                    if emit:
                        emit(event.delta)
                    pieces.append(event.delta)
                elif event.type.startswith("response.refusal."):
                    refused = True
                elif event.type == "response.completed":
                    self.last_finish_reason = "refusal" if refused else "stop"
                elif event.type == "response.incomplete":
                    details = event.response.incomplete_details
                    self.last_finish_reason = (
                        "length"
                        if details and details.reason == "max_output_tokens"
                        else "incomplete"
                    )
                elif event.type in {"response.failed", "error"}:
                    raise RuntimeError("OpenAI generation failed")
        if self.last_finish_reason is None:
            raise RuntimeError("OpenAI stream ended without a terminal event")
        return "".join(pieces).strip(), first, (time.perf_counter() - start) * 1000
