"""Use the same evidence-bound conversation flow for MLX and CPU inference."""

import json
import re

from app.generation import DEFAULT_LANGUAGE, NativeInstruct, ERROR_CODE, sentences
from app.prompts.conversation import DIAGNOSIS, SUPPORT, COMPLETE, COMPARISON


def request_language(text: str) -> str:
    """Detect the original request independently of the English retrieval query."""
    try:
        from langdetect import DetectorFactory, LangDetectException, detect
    except ImportError:
        return DEFAULT_LANGUAGE
    DetectorFactory.seed = 0
    try:
        return detect(text)
    except LangDetectException:
        return DEFAULT_LANGUAGE


def passage_text(item, evidence):
    """Do not invite a citation to a clipped sentence repeated intact in a neighbor."""
    text = item.content
    for other in evidence:
        if other is item or (other.code, other.section) != (item.code, item.section):
            continue
        if other.offset <= item.offset or other.offset >= item.offset + len(text):
            continue
        overlap = text[other.offset - item.offset :]
        if not other.content.startswith(overlap):
            continue
        boundaries = list(re.finditer(r"(?<=[.!?])\s+|\n+", overlap))
        if boundaries and not text.rstrip().endswith((".", "!", "?")):
            cut = other.offset - item.offset + boundaries[-1].end()
            text = text[:cut].rstrip()
    return text


class ConversationalModel(NativeInstruct):
    history: tuple = ()
    language: str = DEFAULT_LANGUAGE
    emit = None

    def generate_with_timings(self, question, evidence, *, repair_reason=None):
        if not evidence:
            return "[ABSTAIN]", None, 0.0
        data = dict(
            history=self.history,
            passages=[
                dict(
                    source=e.citation_id,
                    code=e.code,
                    title=e.title,
                    section=e.section,
                    text=passage_text(e, evidence),
                )
                for e in evidence
            ],
            previous_validation_error=repair_reason,
            question=question,
        )
        # The wire format is private. Publish only the validated answer through the API.
        instruction = DIAGNOSIS
        if len(set(ERROR_CODE.findall(question))) > 1:
            instruction += COMPARISON
        if self.language:
            instruction += f" Required response language (ISO code) is {self.language}. Write every sentence in this language."
        if repair_reason and repair_reason.get("error") in (
            "wrong_citation_mapping",
            "ambiguous_code_mapping",
        ):
            instruction += " The prior sentence cited the wrong subjects. The missing_sources field lists candidate IDs by code, not verified support. Rebuild the answer with a separate sentence for each subject and select only passages that justify that sentence."
        elif repair_reason:
            instruction += " Revise the supported draft to cover the missing subjects and any unanswered parts of the question. Return the entire corrected answer. Only passages are evidence."
        raw, first, ms = self.complete(json.dumps(data, ensure_ascii=False), 512, instruction)
        if self.last_finish_reason != "stop" or self.explicit_abstention(raw):
            return "[ABSTAIN]", first, ms
        return self.bind_claims(raw, evidence), first, ms

    @classmethod
    def bind_claims(cls, raw, evidence):
        """A missing or ambiguous source must never default to the first result."""
        claims = cls.claim_list(raw)
        if not isinstance(claims, list) or not 1 <= len(claims) <= 20:
            return ""
        by_id = {e.citation_id: e for e in evidence}
        lines = []
        for claim in claims:
            if not isinstance(claim, dict):
                return ""
            if set(claim) == {"source", "phrase"}:
                keys = [claim["source"]]  # Original single-passage format.
            elif set(claim) == {"sources", "phrase"}:
                keys = claim["sources"]
            else:
                return ""
            if (
                not isinstance(keys, list)
                or not 1 <= len(keys) <= len(by_id)
                or any(not isinstance(key, str) or key not in by_id for key in keys)
                or len(set(keys)) != len(keys)
            ):
                return ""
            phrase = claim["phrase"]
            if not isinstance(phrase, str):
                return ""
            phrase = phrase.strip()
            if not phrase or len(phrase) > 650 or re.search(r"[{}\[\]\n\r]", phrase):
                return ""
            codes = {by_id[key].code for key in keys}
            if len(codes) == 1 and not ERROR_CODE.search(phrase):
                phrase = f"{by_id[keys[0]].code} — {phrase}"
            # Preserve exactly the requested IDs. The guard checks each sentence
            # against their codes and can request a corrected binding on retry.
            markers = " ".join(f"[{key}]" for key in keys)
            for sentence in sentences(phrase):
                if sentence.strip():
                    lines.append(f"{sentence.strip().rstrip('.!?')} {markers}.")
        return "\n".join(dict.fromkeys(lines))

    def generate(self, question, evidence):
        return self.generate_with_timings(question, evidence)[0]

    def _judge(self, instruction, *, expected="YES", **data):
        verdict, _, _ = self.complete(json.dumps(data, ensure_ascii=False), 8, instruction)
        return (
            self.last_finish_reason == "stop" and verdict.strip().rstrip(".!").upper() == expected
        )

    def supports(self, question, claim, cited):
        return self._judge(
            SUPPORT,
            question=question,
            claim=claim,
            evidence=[
                dict(code=e.code, title=e.title, section=e.section, text=e.content) for e in cited
            ],
        )

    def complete_answer(self, question, answer, *, evidence=()):
        return self._judge(
            COMPLETE,
            expected="COMPLETE",
            evidence=[dict(source=e.citation_id, code=e.code, text=e.content) for e in evidence],
            question=question,
            answer=answer,
        )
