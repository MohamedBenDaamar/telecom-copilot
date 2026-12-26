"""Historical selectors for reproducing offline baselines only."""

import re

NUMBER = re.compile(r"(?<!\w)[0-9]{3,6}(?!\w)")

VOLUME = re.compile(
    r"\s*(?:sms|mms|messages?|textos?|segments?|envois?|minutes?|secondes?|heures?|jours?|ms|€|%)\b",
    re.I,
)
SIMPLE = re.compile(
    r"(?:code|erreur|error)?\s*#?[0-9]{3,6}(?:(?:\s*(?:vs\.?|/|,|et|and|ou|↔)\s*|\s+)#?[0-9]{3,6})*\s*[?.!]*",
    re.I,
)
AMOUNT = re.compile(
    r"\b(?:volume|quantit[eé]|total|batch|count|nombre|lot)\b(?:\s+(?:estim[eé]e?|de|of|is|at|à|a|des|envois|messages|sms|est)){0,3}\s*[:=]?\s*$",
    re.I,
)


def numbers(text: str) -> tuple[list[str], str, bool]:
    """Track all explicit numeric mentions separately from amounts and durations."""
    codes = []
    quantity = False

    def classify(m):
        nonlocal quantity
        if (VOLUME.match(text, m.end()) or AMOUNT.search(text[: m.start()])) and not re.search(
            r"(?:code|erreur|error)\s*#?\s*$", text[: m.start()], re.I
        ):
            quantity = True
            return "un volume de"
        codes.append(m.group())
        return m.group()

    cleaned = NUMBER.sub(classify, text)
    return list(dict.fromkeys(codes)), cleaned, quantity


def preferred_sections(query: str) -> tuple[str, ...]:
    definition = re.search(
        r"signifi|veut dire|signal[eé]|défini|diagnostic|prouve|déduire|différence|distinguer"
        r"|qu.est.ce que|^\s*(?:code |erreur )?3\d{4}\s*\??$",
        query,
        re.I,
    )
    troubleshooting = re.search(
        r"vérifi|contrôl|test|prépar|résou|corrig|faire|répéter|surveill|retrouv|"
        r"comment|réessai|réessay|noter|dépann|solution|procédure",
        query,
        re.I,
    )
    sections = []
    if troubleshooting:
        sections.append("Possible solutions")
    if definition:
        sections.append("Description")
    return tuple(sections)


def section_rank(query: str, fused: list[dict]) -> list[dict]:
    """Promote intent matches within RRF candidates, retaining their original scores."""
    preferred = preferred_sections(query)
    if not preferred:
        return fused
    codes = list(dict.fromkeys(re.findall(r"\b3\d{4}\b", query)))
    if not codes:
        # Keep the code at each rank for symptom-only queries.
        groups: dict[str, list[dict]] = {}
        for hit in fused:
            groups.setdefault(hit["payload"]["code"], []).append(hit)
        ordered = {
            code: iter(sorted(hits, key=lambda h: h["payload"]["section"] not in preferred))
            for code, hits in groups.items()
        }
        return [next(ordered[hit["payload"]["code"]]) for hit in fused]

    matches = [hit for hit in fused if hit["payload"]["code"] in codes]
    # Give each requested code one slot per intent before filling from RRF.
    promoted = []
    for section in preferred:
        for code in codes:
            for hit in matches:
                if hit["payload"]["code"] == code and hit["payload"]["section"] == section:
                    promoted.append(hit)
                    break
    selected = {h["id"] for h in promoted}
    remaining = [h for h in matches if h["id"] not in selected]
    remaining.sort(key=lambda h: h["payload"]["section"] not in preferred)
    return promoted + remaining + [h for h in fused if h["payload"]["code"] not in codes]
