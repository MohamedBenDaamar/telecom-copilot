"""Bind model-selected references to visible items in the current conversation."""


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
