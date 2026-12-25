"""Scope references to displayed items. A new topic closes the previous list."""

import re
import unicodedata


_ORDINALS = {
    name: index
    for names in (
        "premier deuxieme troisieme quatrieme cinquieme sixieme septieme huitieme neuvieme dixieme "
        "onzieme douzieme treizieme quatorzieme quinzieme seizieme dix-septieme dix-huitieme dix-neuvieme vingtieme",
        "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth "
        "thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth",
    )
    for index, name in enumerate(names.split(), 1)
}
_ORDINALS.update(premiere=1, seconde=2)


def list_position(prompt: str) -> int | None:
    """Resolve a standalone ordinal, never 'first check' or two competing references."""
    words = "".join(
        c for c in unicodedata.normalize("NFKD", prompt.casefold()) if not unicodedata.combining(c)
    )
    if sum(word in _ORDINALS for word in re.findall(r"[a-z-]+", words)) != 1:
        return None
    positions = []
    for match in re.finditer(r"\b(?:le|la|the)\s+([a-z-]+)\b", words):
        position = _ORDINALS.get(match[1])
        if position and re.match(
            r"^(?:\s+(?:code|fiche|one|entry))?\s*(?:$|[.,!?;:])", words[match.end() :]
        ):
            positions.append(position)
    return positions[0] if len(positions) == 1 else None


def subjects(history, reference):
    if not history:
        return []
    active = history[-1].codes
    if reference not in ("other", "all", "first", "second", "ordinal", "last"):
        return active
    for turn in reversed(history):
        if not turn.codes or not set(active).issubset(turn.codes):
            break
        if len(turn.codes) > 1:
            if reference == "other":
                return [code for code in turn.codes if code not in active]
            return turn.codes
    return [] if reference == "other" else active
