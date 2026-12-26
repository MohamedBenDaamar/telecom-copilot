"""Model runtime, source binding and semantic validation for live diagnostic answers."""

from __future__ import annotations
import json
import re
import time
from dataclasses import asdict, dataclass

DEFAULT_LANGUAGE = "en"
ABSTENTIONS = {
    "en": "I can’t give a reliable answer based on the available evidence.",
    "fr": "Je ne peux pas répondre de façon fiable avec les preuves disponibles.",
}
ABSTENTION = ABSTENTIONS[DEFAULT_LANGUAGE]


def abstention_text(language: str) -> str:
    return ABSTENTIONS.get(language, ABSTENTION)


CITATION = re.compile(r"\[C(?P<number>[1-9][0-9]*)\]")
ERROR_CODE = re.compile(r"\b3[0-9]{4}\b")


def sentences(value):
    # Decimal points, E.164 and abbreviations within tokens stay intact.
    value = re.sub(r"([.!?])\s+(\[C\d+\](?:\s*\[C\d+\])*)", r" \2\1", value)
    return re.split(r"(?<=[.!?])\s+|\n+", value.strip())


def complete_context(hit, sections):
    """Extend a retrieved chunk to sentence boundaries in its verified source section."""
    payload = hit["payload"]
    source = sections[(payload["source"], payload["section"])]
    start = payload["offset"]
    end = start + len(payload["content"])
    if source[start:end] != payload["content"]:
        raise ValueError("Source snapshot differs from indexed passage")
    boundaries = [0, *(m.end() for m in re.finditer(r"(?<=[.!?])\s+|\n+", source)), len(source)]
    left = max(boundary for boundary in boundaries if boundary <= start)
    right = min(boundary for boundary in boundaries if boundary >= end)
    return {
        **hit,
        "payload": {
            **payload,
            "content": source[left:right].strip(),
            "offset": left,
            "sentence_aligned": True,
        },
    }


def _normalise(value: str) -> str:
    return " ".join(re.findall(r"\w+", value.casefold()))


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
    offset: int = 0
    sentence_aligned: bool = False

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
            offset=payload.get("offset", 0),
            sentence_aligned=payload.get("sentence_aligned", False),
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


class NativeInstruct:
    qwen_3b = "mlx-community/Qwen2.5-3B-Instruct-4bit"
    qwen_4b = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
    revisions = {
        qwen_3b: "4f83f8f146fdf28b512a06562b671d7af4fab457",
        qwen_4b: "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b",
    }

    def __init__(self, model_name=qwen_4b):
        from mlx_lm import load

        self.model_name = model_name
        self.revision = self.revisions[model_name]
        self.model, self.tokenizer = load(model_name, revision=self.revision)

    def complete(self, prompt, limit, instruction=None, *, emit=None):
        from mlx_lm import stream_generate

        start = time.perf_counter()
        messages = [{"role": "system", "content": instruction}] if instruction else []
        messages.append({"role": "user", "content": prompt})
        tokens = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True)
        first = None
        pieces = []
        self.last_finish_reason = None
        for response in stream_generate(self.model, self.tokenizer, tokens, max_tokens=limit):
            if first is None and response.text:
                first = (time.perf_counter() - start) * 1000
            if emit and response.text:
                emit(response.text)
            pieces.append(response.text)
            self.last_finish_reason = response.finish_reason
        return "".join(pieces).strip(), first, (time.perf_counter() - start) * 1000

    @staticmethod
    def explicit_abstention(raw):
        if raw.strip().upper() == "[ABSTAIN]":
            return True
        value = NativeInstruct.claim_list(raw)
        return isinstance(value, list) and len(value) == 0

    @staticmethod
    def claim_list(raw):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
        try:
            response = json.loads(text)
        except ValueError:
            return None
        return response.get("claims") if isinstance(response, dict) else response


class GroundedAnswerGenerator:
    """Validate source bindings mechanically and meaning with the model."""

    def __init__(self, generator):
        self.generator = generator
        self.feedback: dict = {}

    def answer(self, question: str, evidence: list[Evidence]) -> GroundedAnswer:
        if not evidence:
            return self._abstain("no_evidence")
        return self.validate(question, evidence, self.generator.generate(question, evidence))

    def validate(self, question: str, evidence: list[Evidence], raw: str) -> GroundedAnswer:
        self.feedback = {}
        raw = raw.strip()
        if not raw:
            return self._abstain("empty_generation")
        if "[ABSTAIN]" in raw.upper():
            return self._abstain("generator_abstained")
        by_id = {item.citation_id: item for item in evidence}
        required = set(ERROR_CODE.findall(question))
        claims = []
        # Never attempt to repair a broken source binding by dropping that sentence.
        for line in sentences(raw):
            if not line.strip():
                continue
            markers = list(dict.fromkeys(m[0][1:-1] for m in CITATION.finditer(line)))
            if not markers:
                return self._abstain("uncited_sentence")
            unknown = set(markers) - by_id.keys()
            if unknown:
                return self._abstain("unknown_citation:" + ",".join(sorted(unknown)))
            cited = [by_id[m] for m in markers]
            codes = {e.code for e in cited}
            mentioned = set(ERROR_CODE.findall(line))
            if not mentioned <= codes:
                self.feedback["missing_sources"] = {
                    code: [e.citation_id for e in evidence if e.code == code]
                    for code in sorted(mentioned - codes)
                }
                return self._abstain("wrong_citation_mapping")
            if len(codes) > 1 and mentioned != codes:
                return self._abstain("ambiguous_code_mapping")
            claim = re.sub(r"\s+([.!?])$", r"\1", CITATION.sub("", line)).strip()
            if not _normalise(claim) or _normalise(claim) == _normalise(question):
                return self._abstain("question_echo")
            claims.append((line.strip(), claim, cited))

        kept = []
        used: dict[str, Evidence] = {}
        for sentence, claim, sources in claims:
            if self.generator.supports(question, claim, sources) is True:
                kept.append(sentence)
                used.update((e.citation_id, e) for e in sources)
        if not kept:
            return self._abstain("unsupported_claim")
        answer = "\n".join(kept)
        covered = {e.code for e in used.values()} & set(ERROR_CODE.findall(answer))
        missing = required - covered
        if missing:
            self.feedback = dict(supported_draft=answer, missing_codes=sorted(missing))
            return self._abstain("incomplete_codes")
        # Verify every final answer, including a single sentence or a shortened draft.
        if self.generator.complete_answer(question, answer, evidence=evidence) is not True:
            self.feedback["supported_draft"] = answer
            return self._abstain("incomplete_answer")
        return GroundedAnswer("answered", answer, tuple(asdict(e) for e in used.values()))

    def _abstain(self, reason: str) -> GroundedAnswer:
        return GroundedAnswer(
            "abstained",
            abstention_text(getattr(self.generator, "language", DEFAULT_LANGUAGE)),
            (),
            reason,
        )
