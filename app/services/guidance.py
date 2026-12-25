"""Generate service guidance without letting an ungrounded reply act as a diagnosis."""

import json
from app.catalogue import catalogue
from app.dialogue import valid_guidance
from app.prompts.conversation import SERVICE, VERIFY


def service_reply(chat, route, model):
    cards = catalogue()
    facts = dict(
        name="TelecomCopilot",
        scope="Twilio SMS delivery",
        tools=["browse catalogue", "explain codes", "compare", "diagnose from documentation"],
        records=len(cards),
        categories=sorted({v["category"] for v in cards.values()}),
        read_only=True,
        account_access=False,
        route=route.model_dump(),
        filters=chat.filters.model_dump(),
        passage_limit=chat.top_k,
    )
    context = dict(facts=facts, request=chat.prompt, previous=[m.reply for m in chat.history[-2:]])
    for attempt in range(2):
        text, _, _ = model.complete(
            json.dumps(context, ensure_ascii=False),
            160,
            SERVICE,
            emit=None if attempt or route.codes else model.emit,
        )
        if (
            model.last_finish_reason != "stop"
            or not valid_guidance(route, text)
            or text in context["previous"]
        ):
            context["retry"] = "Rephrase using only supplied service facts."
            continue
        verdict, _, _ = model.complete(
            json.dumps(dict(facts=facts, reply=text), ensure_ascii=False), 5, VERIFY
        )
        if model.last_finish_reason == "stop" and verdict.strip().rstrip(".").upper() == "YES":
            return text
    return None
