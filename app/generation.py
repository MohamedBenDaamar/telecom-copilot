"""Grounded answer generation with citation and abstention guards.

The generator deliberately treats retrieved passages as the only source of
facts.  A model may propose wording, but the response is rejected unless every
non-empty sentence carries citations that were present in the supplied
evidence.  This module has no network fallback and never invents a citation.
"""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from typing import Callable, Protocol

from .retrieval.corpus import CACHE

CITATION = re.compile(r"\[C(?P<number>[1-9][0-9]*)\]")
ERROR_CODE = re.compile(r"\b3[0-9]{4}\b")
SENTENCE = re.compile(r"[^.!?]+[.!?](?:\s*\[C[1-9][0-9]*\])*|[^.!?]+$")


@dataclass(frozen=True)
class Evidence:
    """A passage that is explicitly made available to the generator."""

    citation_id: str
    passage_id: str
    code: str
    source: str
    title: str
    section: str
    content: str
    score: float | None = None

    @classmethod
    def from_hit(cls, hit: dict, citation_number: int) -> "Evidence":
        payload = hit["payload"]
        return cls(
            citation_id=f"C{citation_number}",
            passage_id=str(hit["id"]),
            code=payload["code"],
            source=payload["source"],
            title=payload["title"],
            section=payload["section"],
            content=payload["content"],
            score=float(hit["score"]) if hit.get("score") is not None else None,
        )


@dataclass(frozen=True)
class GroundedAnswer:
    """Serializable answer result, including an explicit abstention reason."""

    status: str
    answer: str
    citations: tuple[dict, ...]
    abstention_reason: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


class TextGenerator(Protocol):
    def __call__(self, prompt: str) -> str: ...


def evidence_from_hits(hits: list[dict], limit: int = 5) -> list[Evidence]:
    """Convert retrieval hits into stable, model-visible citation IDs."""
    if not 1 <= limit <= 5:
        raise ValueError("limit must be between 1 and 5")
    return [Evidence.from_hit(hit, number) for number, hit in enumerate(hits[:limit], 1)]


def build_prompt(question: str, evidence: list[Evidence]) -> str:
    """Build the French grounded-generation prompt with an evidence boundary."""
    if not question.strip():
        raise ValueError("question must not be empty")
    if not evidence:
        raise ValueError("at least one evidence passage is required")
    blocks = []
    for item in evidence:
        blocks.append(
            f"[{item.citation_id}] code={item.code} titre={item.title} "
            f"section={item.section}\n{item.content}"
        )
    context = "\n\n".join(blocks)
    return (
        "Tu es un assistant de diagnostic SMS. Réponds en français et utilise "
        "uniquement les passages CONTEXTE ci-dessous. Chaque phrase qui affirme "
        "un fait doit se terminer par une ou plusieurs citations [C1], [C2], etc. "
        "Ne déduis pas un code qui n'est pas présent dans le contexte. Si le "
        "contexte ne permet pas une réponse fiable, réponds exactement "
        "[ABSTAIN] Preuves insuffisantes.\n\n"
        f"QUESTION\n{question.strip()}\n\nCONTEXTE\n{context}\n\nRÉPONSE\n"
    )


class LocalTransformersGenerator:
    """Lazy local text-generation adapter; no remote inference is performed."""

    def __init__(self, model_name: str | None = None, max_new_tokens: int = 256):
        self.model_name = model_name or os.getenv("GENERATION_MODEL", "google/flan-t5-small")
        self.max_new_tokens = max_new_tokens
        os.environ.setdefault("HF_HOME", str(CACHE / "huggingface"))
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name)
        self.model.eval()
        self.model.to("cpu")

    def __call__(self, prompt: str) -> str:
        tokens = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        with self.torch.inference_mode():
            output = self.model.generate(**tokens, max_new_tokens=self.max_new_tokens)
        return self.tokenizer.decode(output[0], skip_special_tokens=True).strip()


class ExtractiveGenerator:
    """Deterministic local generator useful for smoke tests and safe fallback."""

    def __call__(self, prompt: str) -> str:
        match = re.search(r"\[C1\].*?\n(?P<content>.*?)(?:\n\n|$)", prompt, re.S)
        if not match:
            return "[ABSTAIN]"
        sentence = re.split(r"(?<=[.!?])\s+", match.group("content").strip(), maxsplit=1)[0]
        return f"{sentence} [C1]"


class GroundedAnswerGenerator:
    """Run a text generator and reject unsupported or uncited output."""

    def __init__(self, generator: TextGenerator | Callable[[str], str]):
        self.generator = generator

    def answer(self, question: str, evidence: list[Evidence]) -> GroundedAnswer:
        if not evidence:
            return self._abstain("no_evidence")
        raw = self.generator(build_prompt(question, evidence)).strip()
        if not raw:
            return self._abstain("empty_generation")
        if "[ABSTAIN]" in raw.upper():
            return self._abstain("generator_abstained")

        by_marker = {item.citation_id: item for item in evidence}
        markers = [f"C{match.group('number')}" for match in CITATION.finditer(raw)]
        unknown = sorted(set(markers) - set(by_marker))
        if unknown:
            return self._abstain("unknown_citation:" + ",".join(unknown))
        if not markers:
            return self._abstain("missing_citation")

        allowed_codes = {item.code for item in evidence}
        mentioned_codes = set(ERROR_CODE.findall(raw))
        if not mentioned_codes <= allowed_codes:
            return self._abstain("code_not_in_evidence")
        for sentence in SENTENCE.findall(raw):
            if sentence.strip() and not CITATION.search(sentence):
                return self._abstain("uncited_sentence")

        citations = tuple(asdict(by_marker[marker]) for marker in dict.fromkeys(markers))
        return GroundedAnswer("answered", raw, citations)

    @staticmethod
    def _abstain(reason: str) -> GroundedAnswer:
        return GroundedAnswer(
            "abstained",
            "Je ne peux pas répondre de façon fiable avec les preuves disponibles.",
            (),
            reason,
        )
