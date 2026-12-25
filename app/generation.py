"""Grounded answer generation with citation and abstention guards.

The generator deliberately treats retrieved passages as the only source of
facts.  A model may propose wording, but the response is rejected unless every
non-empty sentence carries citations that were present in the supplied
evidence.  This module has no network fallback and never invents a citation.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass
from typing import Callable, Protocol

from .retrieval.corpus import CACHE

CITATION = re.compile(r"\[C(?P<number>[1-9][0-9]*)\]")
ERROR_CODE = re.compile(r"\b3[0-9]{4}\b")
CONTEXT_FIELD = re.compile(r"\b(?:code|titre|section)\s*=")
COMPARISON = re.compile(r"\b(différence entre|distinguer|comparer)\b", re.I)
QUALIFIED = re.compile(
    r"\b(peu[vt](ent)?|pourrai[te]?(nt)?|possible[s]?|susceptible[s]?|si|"
    r"hypothèse[s]?|éventuel\w*|aurait|auraient)\b",
    re.I,
)
CHECK_REQUEST = re.compile(
    r"\b(?:quelles? (?:premières? )?vérifications?|que vérifier|comment vérifier|"
    r"quels? [^?.]{0,32} vérifier|quelles? [^?.]{0,32} vérifier)\b",
    re.I,
)
SOURCE_ACTION = re.compile(
    r"\b(?:ask|test|try|check|verify|confirm|review|look up|inspect|collect|contact|"
    r"ensure|validate|compare|examine|consult|monitor|use|open|record|reduce|send)\b",
    re.I,
)
ANSWER_ACTION = re.compile(
    r"\b(?:demand|test|essay|vérifi|confirm|contrôl|consult|examin|collect|contact|"
    r"assur|compar|inspect|surveill|utilis|ouvr|relev|rédui|envoy|valid)\w*",
    re.I,
)
# A short test message does not establish a delivery failure mechanism.
SHORT_TRIAL = re.compile(r"(?:one|single)[-‑ ]segment|shorter (?:message|body)", re.I)
TRIAL_INFERENCE = re.compile(
    r"hypothèse|écart|élimin|exclu|isol[ée]|problème|caus[ée]|origine|traitement|"
    r"structure|format du message|confirmer que|prouv|déduire|diagnosti|résou|"
    r"plus facilement|mieux (?:reçu|livré)|(?:lié|dû|liée) .{0,30}longueur",
    re.I,
)
SEGMENT_DIAGNOSIS = re.compile(
    r"segmentati|concatén|découpage|fractionnement|découper|segmenter|"
    r"taille des segments|plusieurs segments|multi[- ]?segments?",
    re.I,
)
SEGMENT_SUPPORT = re.compile(
    r"segment(?:ing|ation)|concatenat|(?:multiple|additional) segments|"
    r"plusieurs segments|segments supplémentaires",
    re.I,
)


def unsupported_segment_claim(question, claim, cited):
    text = " ".join(item.content for item in cited)
    if re.search(r"encodage|encodé", claim, re.I) and not re.search(
        r"encod(?:ed|ing|age|é)", text, re.I
    ):
        return True
    if SEGMENT_SUPPORT.search(text):
        return False
    if SEGMENT_DIAGNOSIS.search(claim):
        return True
    trial = re.search(r"court|un seul segment|un segment|raccourci", question + " " + claim, re.I)
    if not trial or not SHORT_TRIAL.search(text):
        return False
    # A passage may explicitly license isolating the sender type or content.
    # Remove only that supported clause so any added diagnosis is still checked.
    if re.search(r"isolate sender type or content.related delivery issues", text, re.I):
        claim = re.sub(
            r"isoler les problèmes (?:de livraison )?liés au type d[’'](?:expéditeur|envoyeur) ou au contenu",
            "",
            claim,
            flags=re.I,
        )
    return bool(TRIAL_INFERENCE.search(claim))


# Symptom vocabulary for French questions over English source passages.
# Generic channel words (e.g. "SMS") alone do not establish diagnostic intent.
SYMPTOMS = (
    (r"injoignable|hors réseau|sans réseau|hors ligne", r"unreachable|network|signal|offline"),
    (r"filtr|bloqu", r"filter|block"),
    (r"ligne fixe", r"landline"),
    (r"destination inconnue|mal format", r"unknown|format"),
    (r"file d.attente|débit|satur", r"queue|rate|limit|throughput"),
    (r"compte suspendu", r"suspend"),
    (r"non (livré|reçu)|échec de livraison", r"deliver|undelivered"),
)


def relevant(question, evidence):
    codes = set(ERROR_CODE.findall(question))
    if codes:
        diagnostic = re.search(
            r"signifi|veut dire|signal|vérifi|diagnosti|disting|compar|tester|examin|résou|"
            r"corrig|surveill|retrouv|document|prouv|prépar|échec|échou|rejet|filtr|livraison|que faire|retourn|traiter",
            question,
            re.I,
        )
        code_lookup = re.fullmatch(r"\s*(?:(?:code|erreur)\s+)?3\d{4}\s*\??\s*", question, re.I)
        return bool(diagnostic or code_lookup) and codes <= {item.code for item in evidence}
    if not re.search(
        r"\b(sms|message|mobile|téléphone|numéro|destination|destinataire|expéditeur|twilio)\b"
        r"|ligne fixe",
        question,
        re.I,
    ):
        return False
    text = " ".join(f"{item.title} {item.content}" for item in evidence)
    return any(
        re.search(intent, question, re.I) and re.search(support, text, re.I)
        for intent, support in SYMPTOMS
    )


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


class TextGenerator(Protocol):
    def __call__(self, prompt: str) -> str: ...


class StructuredGenerator(Protocol):
    def generate(self, question: str, evidence: list[Evidence]) -> str: ...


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

    def generate(self, question: str, evidence: list[Evidence]) -> str:
        return self(build_prompt(question, evidence))

    def generate_with_timings(self, question: str, evidence: list[Evidence]):
        from threading import Thread
        from transformers import TextIteratorStreamer

        prompt = build_prompt(question, evidence)
        tokens = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        streamer = TextIteratorStreamer(self.tokenizer, skip_special_tokens=True)
        started = time.perf_counter_ns()
        thread = Thread(
            target=self.model.generate,
            kwargs={**tokens, "streamer": streamer, "max_new_tokens": self.max_new_tokens},
        )
        thread.start()
        first_token_ms = None
        chunks = []
        for chunk in streamer:
            if first_token_ms is None:
                first_token_ms = (time.perf_counter_ns() - started) / 1e6
            chunks.append(chunk)
        thread.join()
        return "".join(chunks).strip(), first_token_ms, (time.perf_counter_ns() - started) / 1e6


class NativeInstruct:
    qwen_3b = "mlx-community/Qwen2.5-3B-Instruct-4bit"
    qwen_4b = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
    revisions = {
        qwen_3b: "4f83f8f146fdf28b512a06562b671d7af4fab457",
        qwen_4b: "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b",
    }

    def __init__(self, model_name=qwen_4b):
        from mlx_lm import load
        from langdetect import DetectorFactory

        DetectorFactory.seed = 0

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

    def generate_with_timings(self, question, evidence, *, repair_reason=None, guidance=""):
        start = time.perf_counter()
        first = None
        self.raw_output = []
        self.retryable_output = False
        answer: list[str] = []
        for code in list(dict.fromkeys(ERROR_CODE.findall(question))) or [None]:
            choices = {item.citation_id: item for item in evidence if not code or item.code == code}
            context = "\n\n".join(
                f"{item.citation_id} | {item.title} | {item.section}\n{item.content}"
                for item in choices.values()
            )
            focus = f"Traite uniquement la partie sur le code {code}." if code else ""
            instruction = (
                "Tu rédiges une réponse de support SMS. Utilise seulement les extraits fournis. "
                "Réponds en français naturel à la question précise. Conserve les réserves, "
                "conditions et négations. Handset = téléphone du destinataire, carrier = opérateur, "
                "short code = numéro court, landline = ligne fixe. Donne la vérification si elle "
                "est demandée. Une cause possible reste une hypothèse. Si plusieurs acteurs "
                "peuvent bloquer un message, conserve cette incertitude. Pour comparer des codes, "
                "précise le diagnostic et le contrôle demandé pour chacun. "
                "Retourne seulement un objet JSON avec une liste claims. Chaque "
                "élément contient source (identifiant de l’extrait) et phrase (une phrase complète "
                "soutenue par cet extrait). Utilise au plus deux éléments, sans répétition. "
                "Si les preuves sont insuffisantes, retourne une liste claims vide."
            )
            instruction += guidance
            if any(SHORT_TRIAL.search(item.content) for item in choices.values()):
                instruction += (
                    " Si la source propose un essai avec un message court, décris le test de "
                    "réception. Ne déduis aucune cause technique de ce seul essai."
                )
                if re.search(r"SMS court|message (?:plus )?court|un seul segment", question, re.I):
                    instruction += (
                        " Réponds par une seule consigne à l’impératif commençant par "
                        "« Vérifiez si ». Traduis la consigne de test et termine la phrase "
                        "après le résultat à observer. Omets toute interprétation de la cause."
                    )
            if repair_reason:
                instruction += (
                    " La proposition précédente a échoué au contrôle " + repair_reason + ". "
                    'Format attendu : {"claims":[{"source":"C1","phrase":"…"}]}. '
                    "Choisis le seul passage qui répond le mieux à cette partie. Donne une "
                    "phrase courte en français, en traduisant fidèlement le titre ou une "
                    "instruction précise. Ne transforme pas une possibilité en certitude. "
                    "Pour une vérification demandée, traduis une action explicitement prescrite "
                    "dans le passage. Une description ou une cause seule ne prescrit aucune action. "
                    "Si une étape demandée manque, retourne une liste vide."
                )
            before = (time.perf_counter() - start) * 1000
            raw, token_ms, _ = self.complete(
                f"{context}\n\nQuestion : {question}\n{focus}", 240, instruction
            )
            finished = getattr(self, "last_finish_reason", "stop")
            self.raw_output.append({"code": code, "completion": raw, "finish_reason": finished})
            if first is None and token_ms is not None:
                first = before + token_ms
            claims = self.parse_claims(raw, choices, code) if finished == "stop" else []
            if not claims:
                self.retryable_output = finished == "length" or (
                    finished == "stop" and not self.explicit_abstention(raw)
                )
                answer = []
                break
            answer.extend(claims)
        unique: dict[str, str] = {}
        for sentence in answer:
            unique.setdefault(_normalise(CITATION.sub("", sentence)), sentence)
        return " ".join(unique.values()) or "[ABSTAIN]", first, (time.perf_counter() - start) * 1000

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

    @classmethod
    def parse_claims(cls, raw, choices, code, *, bind_source_code=False):
        claims = cls.claim_list(raw)
        if not isinstance(claims, list) or not 1 <= len(claims) <= 5:
            return []
        answer = []
        for claim in claims:
            if not isinstance(claim, dict):
                return []
            source = claim.get("source")
            phrase = claim.get("phrase")
            if not isinstance(source, str) or not isinstance(phrase, str):
                return []
            if source not in choices:
                headers = {
                    f"{key} | {item.title} | {item.section}": key for key, item in choices.items()
                }
                source = headers.get(source)
            if source not in choices:
                return []
            if not cls.french_claim(phrase):
                return []
            item = choices[source]
            answer.append(cls.cite_phrase(phrase, item, item.code if bind_source_code else code))
        return answer

    @staticmethod
    def french_claim(phrase):
        from langdetect import LangDetectException, detect

        try:
            return all(detect(part) == "fr" for part in sentences(phrase) if part.strip()) and bool(
                phrase.strip()
            )
        except LangDetectException:
            return False

    @staticmethod
    def cite_phrase(phrase, item, code):
        if not phrase.strip() or CITATION.search(phrase):
            return "[ABSTAIN]"
        if code and code not in ERROR_CODE.findall(phrase):
            phrase = f"Pour le code {code}, {phrase[:1].lower()}{phrase[1:]}"
        return " ".join(
            f"{part.strip().rstrip('.!?')} [{item.citation_id}]."
            for part in sentences(phrase)
            if part.strip()
        )

    def generate(self, question, evidence):
        return self.generate_with_timings(question, evidence)[0]

    def complete_comparison(self, question, answer):
        verdict, _, _ = self.complete(
            f"Question: {question}\nProposed answer: {answer}",
            8,
            "Check completeness, not style. For each side of the comparison, does the "
            "answer give its distinct diagnostic meaning and every check the user asked for? "
            "If a first check is requested, escalation after persistence is insufficient. "
            "A code number alone explains nothing. Reply only YES or NO.",
        )
        return self.last_finish_reason == "stop" and verdict.rstrip(".!").upper() == "YES"

    def supports(self, question, claim, cited):
        sources = "\n".join(f"{item.title} | {item.section}: {item.content}" for item in cited)
        if not QUALIFIED.search(claim):
            if all(item.section.casefold() == "possible causes" for item in cited):
                return False
            attribution = re.search(r"(?:filtré|bloqué|rejeté)\w*\s+par\s+(.+)", claim, re.I)
            if attribution and not re.search(r"\bou\b", attribution.group(1), re.I):
                # Generic incident documentation cannot identify who blocked this individual SMS.
                return False
        # Reject invented numbers before asking the semantic verifier.
        if set(re.findall(r"\b\d+\b", claim)) - set(re.findall(r"\b\d+\b", sources)):
            return False
        verdict, _, _ = self.complete(
            f"Question: {question}\nSources: {sources}\nClaim: {claim}\n"
            "Is this a complete answer sentence in the requested language whose every assertion follows directly "
            "from the cited sources and addresses the question? Reject unsupported causes, "
            "missing qualifiers, changed negations, advice or quantities. "
            "Reply only YES or NO.",
            5,
        )
        return self.last_finish_reason == "stop" and verdict.rstrip(".!").upper() == "YES"


class ExtractiveGenerator:
    """Deterministic structured fallback; it never parses the complete prompt."""

    def generate(self, question: str, evidence: list[Evidence]) -> str:
        if not relevant(question, evidence):
            return "[ABSTAIN]"
        usable: dict[str, tuple[Evidence, str]] = {}
        for item in evidence:
            parts = sentences(item.content)
            for part in parts[int(item.offset > 0 and not item.sentence_aligned) :]:
                if re.match(r"[A-ZÀ-Þ]", part) and part.endswith((".", "!", "?")):
                    usable.setdefault(item.code, (item, part))
                    break
        required_codes = list(dict.fromkeys(ERROR_CODE.findall(question)))
        if not usable or set(required_codes) - usable.keys():
            return "[ABSTAIN]"
        answers = []
        for code in required_codes or [next(iter(usable))]:
            item, sentence = usable[code]
            if item.code in required_codes:
                sentence = f"Le code {item.code} : {sentence}"
            answers.append(f"{sentence} [{item.citation_id}]")
        return " ".join(answers)

    def generate_with_timings(self, question: str, evidence: list[Evidence]):
        started = time.perf_counter_ns()
        raw = self.generate(question, evidence)
        elapsed = (time.perf_counter_ns() - started) / 1e6
        return raw, None, elapsed


class GroundedAnswerGenerator:
    """Run a text generator and reject unsupported or uncited output."""

    def __init__(
        self,
        generator: TextGenerator | StructuredGenerator | Callable[[str], str],
        *,
        require_check=False,
    ):
        self.generator = generator
        self.require_check = require_check

    def answer(self, question: str, evidence: list[Evidence]) -> GroundedAnswer:
        if not evidence:
            return self._abstain("no_evidence")
        if not relevant(question, evidence):
            return self._abstain("insufficient_relevance")
        if hasattr(self.generator, "generate"):
            raw = self.generator.generate(question, evidence).strip()
        else:
            raw = self.generator(build_prompt(question, evidence)).strip()
        return self.validate(question, evidence, raw)

    def validate(self, question: str, evidence: list[Evidence], raw: str) -> GroundedAnswer:
        raw = raw.strip()
        if not raw:
            return self._abstain("empty_generation")
        if "[ABSTAIN]" in raw.upper():
            return self._abstain("generator_abstained")
        query_text = _normalise(question)
        answer_text = _normalise(CITATION.sub("", raw))
        if query_text == answer_text or (
            len(query_text.split()) >= 3 and query_text in answer_text
        ):
            return self._abstain("question_echo")
        if CONTEXT_FIELD.search(raw):
            return self._abstain("context_echo")

        by_marker = {item.citation_id: item for item in evidence}
        markers = [f"C{match.group('number')}" for match in CITATION.finditer(raw)]
        unknown = sorted(set(markers) - set(by_marker))
        if unknown:
            return self._abstain("unknown_citation:" + ",".join(unknown))
        if not markers:
            return self._abstain("missing_citation")

        required_codes = set(ERROR_CODE.findall(question))
        mentioned_codes = set(ERROR_CODE.findall(raw))
        if not required_codes and COMPARISON.search(question):
            if len({by_marker[marker].code for marker in markers}) < 2:
                return self._abstain("incomplete_comparison")
        if not required_codes <= mentioned_codes:
            return self._abstain("incomplete_codes")
        allowed_codes = {item.code for item in evidence}
        if not mentioned_codes <= allowed_codes:
            return self._abstain("code_not_in_evidence")
        needs_initial_checks = len(required_codes) > 1 and re.search(
            r"\ben premier\b|\bpremi[èe]r|\bd[’']abord\b", question, re.I
        )
        initial_checks = set()
        requested_check = self.require_check or CHECK_REQUEST.search(question)
        supported_checks: set[str] = set()
        for sentence in sentences(raw):
            if not sentence.strip():
                continue
            sentence_markers = [
                f"C{match.group('number')}" for match in CITATION.finditer(sentence)
            ]
            if not sentence_markers:
                return self._abstain("uncited_sentence")
            sentence_codes = set(ERROR_CODE.findall(sentence))
            cited_codes = {by_marker[marker].code for marker in sentence_markers}
            if not sentence_codes <= cited_codes:
                return self._abstain("wrong_citation_mapping")
            if len(sentence_codes) > 1 and len(cited_codes) > 1:
                return self._abstain("ambiguous_code_mapping")
            if (
                needs_initial_checks
                and re.search(
                    r"vérifi|contrôl|test|essay|inspect|consult|demand|examin|confirm|assur|compar|verify|check|ensure|review|ask",
                    sentence,
                    re.I,
                )
                and not re.search(r"persist|contact.{0,35}support", sentence, re.I)
            ):
                initial_checks.update(cited_codes)
            claim = re.sub(r"^Le code \d{5}\s*:\s*", "", CITATION.sub("", sentence)).strip()
            cited = [by_marker[m] for m in sentence_markers]
            if unsupported_segment_claim(question, claim, cited):
                return self._abstain("unsupported_segment_diagnosis")
            if requested_check and (ANSWER_ACTION.search(claim) or SOURCE_ACTION.search(claim)):
                supported_checks.update(
                    item.code
                    for item in cited
                    if SOURCE_ACTION.search(item.content) or ANSWER_ACTION.search(item.content)
                )
            if hasattr(self.generator, "supports"):
                supported = self.generator.supports(question, claim, cited)
            else:
                supported = any(
                    _normalise(claim) == _normalise(part)
                    for item in cited
                    for part in sentences(item.content)
                )
            if not supported:
                return self._abstain("unsupported_claim")

        if needs_initial_checks and not required_codes <= initial_checks:
            return self._abstain("missing_initial_check")
        if (len(required_codes) > 1 or COMPARISON.search(question)) and hasattr(
            self.generator, "complete_comparison"
        ):
            if not self.generator.complete_comparison(question, raw):
                return self._abstain("incomplete_comparison")
        if requested_check and (not supported_checks or required_codes - supported_checks):
            return self._abstain("missing_supported_check")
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
