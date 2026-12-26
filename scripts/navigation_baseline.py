"""Local E5 selection for non-diagnostic navigation, with competing intents."""

import re
import unicodedata
from functools import lru_cache
from math import fsum

from app.dialogue import Memory, Plan
from scripts.legacy_ranking import SIMPLE, numbers
from scripts.legacy_ranking import preferred_sections

# Short descriptions of operations, never answers or evaluation utterances.
DESCRIPTIONS = {
    "catalogue": (
        "Catalogue des codes d’erreur Twilio, liste de toutes les erreurs SMS et leurs définitions",
        "Different error codes and their meanings",
        "Twilio error codes",
        "Toutes les erreurs et leurs définitions",
        "Liste des codes SMS",
        "Tous les codes d’erreur Twilio",
        "Liste complète des erreurs de messagerie",
        "All error codes",
        "Les différents codes d’erreur",
        "Je souhaite consulter la liste des codes d'erreur Twilio",
    ),
    "diagnose": (
        "Mon SMS ne passe pas, quel est le problème ?",
        "Je rencontre une erreur de livraison Twilio",
        "Why did my message fail?",
        "I have a Twilio error code",
        "Comment trouver mon code erreur ?",
        "Comment résoudre les erreurs de livraison SMS ?",
        "I need help with an error",
    ),
    "outside": (
        "Nouvelles météo politique et culture",
        "Other APIs, programming, Python exceptions and HTTP codes",
        "Codes d'erreur HTTP et logiciels",
        "Autres services, opérateurs et fournisseurs",
        "Erreur de carte bancaire ou paiement",
        "Codes d'erreur du réseau mobile",
    ),
    "help": (
        "Who are you and what can you do?",
        "Présentation de l'assistant, ses capacités et son nom",
        "Hello",
        "Bonjour",
    ),
    "next": ("La suite de la liste, page suivante", "next page of the list"),
    "compare": ("Comparer deux codes et proposer des vérifications", "compare these two errors"),
}


@lru_cache(maxsize=1)
def operation_vectors(encoder):
    descriptions = [(tool, text) for tool, texts in DESCRIPTIONS.items() for text in texts]
    vectors = encoder.encode([text for _, text in descriptions], "query")
    return [(tool, v) for (tool, _), v in zip(descriptions, vectors, strict=True)]


def nearest(encoder, prompt):
    query = encoder.encode([prompt], "query")[0]
    scores: dict[str, float] = {}
    for tool, vector in operation_vectors(encoder):
        similarity = fsum(a * b for a, b in zip(query, vector, strict=True))
        scores[tool] = max(similarity, scores.get(tool, -1.0))
    first, second = sorted(scores, key=lambda tool: scores[tool], reverse=True)[:2]
    return first, scores[first], scores[first] - scores[second]


def words(text):
    folded = unicodedata.normalize("NFKD", text.casefold())
    return set(re.findall(r"[a-z]+", "".join(c for c in folded if not unicodedata.combining(c))))


def navigation(prompt: str, history: list[Memory], load_encoder) -> Plan | None:
    if SIMPLE.fullmatch(prompt):
        return Plan(tool="lookup", topic="meaning")
    codes, _, quantity = numbers(prompt)
    terms = words(prompt)
    if (
        quantity
        or len(prompt) > 230
        or terms.intersection(
            "send envoie envoi account compte log connecte access accede supprime ignore delete "
            "api http python stripe paypal whatsapp not dont pas sans sauf except instead only uniquement".split()
        )
    ):
        return None
    if codes:
        comparison = terms.intersection(
            "difference differences compare comparer vs between entre distinguer".split()
        )
        checks = terms.intersection(
            "check verify verifier verifications controle controles controler checks".split()
        )
        if len(codes) > 1 and comparison and checks:
            return Plan(tool="diagnose", topic="both")
        return None
    if re.search(r"\d", prompt):
        return None
    paging = bool(history and history[-1].cursor is not None)
    collection = bool(
        terms.intersection(
            "codes errors erreurs les liste list catalogue catalog all tous toutes inventaire dictionary dictionnaire".split()
        )
    )
    subject = bool(
        terms.intersection("code codes err erreur erreurs error errors catalogue catalog".split())
    )
    refinement = "twilio" in terms and (
        "code" in terms
        or bool(
            history
            and words(history[-1].prompt).intersection("codes erreurs errors liste list".split())
        )
    )
    if not (paging or (subject and (collection or refinement))):
        return None
    # Qualified lists, troubleshooting, negation and anaphora require the full planner.
    if "Possible solutions" in preferred_sections(prompt) or terms.intersection(
        "filtrage filtre filtered capacity capacite destination expediteur sender debit queue message "
        "messages campagne campaign entrant entrants inbound mms how why fix resolve where quand "
        "pourquoi mon my mes ces these deux two".split()
    ):
        return None
    tool, score, margin = nearest(load_encoder(), prompt)
    if paging and tool == "next" and score >= 0.87 and margin >= 0.01:
        return Plan(tool="next")
    if (
        tool == "catalogue"
        and subject
        and (collection or refinement)
        and score >= 0.86
        and margin >= 0.006
    ):
        return Plan(tool="catalogue")
    return None
