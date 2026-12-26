"""Focus the historical M4 model on the kind of evidence requested for each explicit code."""

import re
import time
from dataclasses import replace

from app.generation import ERROR_CODE
from scripts.m4_legacy import NativeInstruct
from scripts.legacy_ranking import preferred_sections


def focus_excerpt(item):
    """Present complete diagnostic sentences or an initial check, retaining the citation ID."""
    if item.section == "Description":
        # Separate supplementary causes/examples from the actual definition.
        content = re.split(
            r"(?<=[.!?])\s+(?=This (?:usually|may)\b|Examples of\b|You can see\b)",
            item.content,
            maxsplit=1,
        )[0]
    else:
        lines = item.content.splitlines()
        if re.search(r"(?im)^(?:if|when|unless|only if)\b", item.content):
            return item
        content = next(
            (line for line in lines if re.match(r"^(?:Confirm|Verify|Ensure|Check|Use)\b", line)),
            lines[0],
        )
    return replace(item, content=content)


def focused_evidence(question, evidence):
    sections = preferred_sections(question)
    codes = list(dict.fromkeys(ERROR_CODE.findall(question)))
    if not codes or not sections:
        return evidence
    # Keep the full ranked context for follow-up conditions and specific subtopics.
    if re.search(
        r"\b(?:si|lorsque|après|persist\w*|répété\w*|segment\w*|itinérance|escalade|SID|support|E\.164|Lookup)\b",
        re.sub(r"\bvérifier si\b", "", question, flags=re.I),
        re.I,
    ):
        return evidence
    selected = []
    for section in reversed(sections):
        for code in codes:
            matches = [e for e in evidence if e.code == code and e.section == section]
            if not matches or matches[0].offset != 0:
                return evidence
            selected.append(focus_excerpt(matches[0]))
    return selected


class ChatInstruct(NativeInstruct):
    @staticmethod
    def cite_phrase(phrase, item, code):
        # French modal verbs govern an infinitive. Apply the agreement correction
        # before citation and factual verification, never on the published text.
        phrase = re.sub(
            r"\b((?:pourrai|devrai)(?:t|ent) ne (?:pas|plus) [a-zà-ü]{4,})(?:ez|ers)\b",
            r"\1er",
            phrase,
            flags=re.I,
        )
        return NativeInstruct.cite_phrase(phrase, item, code)

    def generate_with_timings(self, question, evidence, *, repair_reason=None, guidance=""):
        focus = (
            evidence
            if getattr(self, "full_context", False)
            else focused_evidence(question, evidence)
        )
        guidance += " Vouvoyez votre interlocuteur. Ne prétendez pas avoir consulté son compte ou ses journaux. Ne déduisez pas qui a bloqué un envoi si le passage cite plusieurs acteurs possibles."
        if focus is not evidence:
            if len({item.code for item in focus}) == 2 and re.search(
                r"\b(?:distinguer|différencier)\b", question, re.I
            ):
                return self.contrast(question, focus, guidance=guidance)
            guidance += (
                " Pour chaque extrait, donne une seule phrase courte en français, sans anglicisme. "
                "Description : traduis le sens précis du code, en conservant toutes les alternatives "
                "et leurs conditions. Possible solutions : donne uniquement la première vérification "
                "pertinente à l’impératif de politesse. Ne propose pas d’escalade non demandée. "
                "Ne répète pas le code dans la phrase, il sera ajouté automatiquement. "
                "Vocabulaire : unreachable = injoignable, device = téléphone, wireless plan = forfait mobile."
            )
        return super().generate_with_timings(
            question, focus, repair_reason=repair_reason, guidance=guidance
        )

    def contrast(self, question, evidence, *, guidance=""):
        """Present both sides together while keeping one source per claim."""
        start = time.perf_counter()
        choices = {item.citation_id: item for item in evidence}
        context = "\n".join(
            f"{e.citation_id} | {e.code} | {e.section} : {e.content}" for e in evidence
        )
        system = (
            "Pour chaque code donne le sens exact puis le contrôle permettant de les distinguer, "
            "si documenté. Utilise seulement les preuves. Rédige en français naturel. "
            "Distingue explicitement les deux situations pour ce numéro. Une phrase par extrait, "
            "avec le numéro de code correspondant, sans fusionner les codes. "
            "Garde toutes les conditions et les alternatives. Traduis ‘short code’ par numéro court "
            "et ‘carrier’ par opérateur. Réponds seulement en JSON avec une liste claims contenant "
            "source (identifiant C de l’extrait) et phrase (phrase complète). "
            "Si les informations manquent, retourne une liste vide."
        )
        raw, first, _ = self.complete(context + "\n" + question, 400, system + guidance)
        self.raw_output = [{"completion": raw, "finish_reason": self.last_finish_reason}]
        self.retryable_output = False
        claims = []
        if self.last_finish_reason == "stop":
            claims = self.parse_claims(raw, choices, None, bind_source_code=True)
        return " ".join(claims) or "[ABSTAIN]", first, (time.perf_counter() - start) * 1000
