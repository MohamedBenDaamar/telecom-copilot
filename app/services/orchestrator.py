"""Interpret a turn with a bounded, read-only plan. Never dispatch arbitrary model text."""

import re
from app.dialogue import Plan, Route, plan_turn, resolve
from app.retrieval.hybrid import preferred_sections
from app.schemas.chat import WorkerRequest
from app.services.memory import list_position


def select_tool(chat: WorkerRequest, model) -> tuple[Plan, Route]:
    plan = plan_turn(chat.prompt, chat.history, model)
    if (
        chat.history
        and chat.history[-1].cursor is not None
        and plan.tool in ("lookup", "diagnose", "clarify", "catalogue")
        and not re.search(r"\d", chat.prompt)
        and (position := list_position(chat.prompt))
    ):
        changes = dict(reference="ordinal", position=position, tool="diagnose")
        if preferred_sections(chat.prompt) == ("Description",):
            changes["topic"] = "meaning"
        plan = plan.model_copy(update=changes)
    # A clarification about an explicitly requested inventory can be resolved
    # by inspecting the catalogue. Never override a diagnostic, refusal or filter.
    if plan.tool == "clarify" and not re.search(r"\d", chat.prompt):
        plural = re.search(r"\b(?:codes|errors|erreurs)\b", chat.prompt, re.I)
        inventory = re.search(
            r"\b(?:liste|list|catalogue|catalog|diff\w*|tous|toutes|all|definitions?|définitions?)\b",
            chat.prompt,
            re.I,
        )
        if plural and inventory:
            plan = plan.model_copy(update={"tool": "catalogue"})
    route = resolve(chat, plan, chat.history)
    if (
        route.tool == "clarify"
        and route.reason == "unclear"
        and not route.codes
        and re.search(r"\b(?:sms|mms|twilio)\b", chat.prompt, re.I)
        and re.search(
            r"\b(?:différence entre|difference between|compare[rz]?)\b.+\b(?:et|and|to|with)\b.+",
            chat.prompt,
            re.I,
        )
    ):
        plan = plan.model_copy(update={"tool": "diagnose", "topic": "specific"})
        route = resolve(chat, plan, chat.history)
    if route.tool == "lookup" and not route.missing:
        # Even a single bare code requires retrieval and a grounded explanation.
        route = route.model_copy(update={"tool": "diagnose"})
        if plan.topic == "specific":
            plan = plan.model_copy(update={"topic": "meaning"})
    if (
        route.tool == "diagnose"
        and len(route.codes) == 1
        and plan.reference != "none"
        and preferred_sections(chat.prompt) == ("Description",)
        and plan.topic == "specific"
    ):
        plan = plan.model_copy(update={"topic": "meaning"})
    if route.tool == "diagnose" and route.codes:
        facets = preferred_sections(chat.prompt)
        if len(route.codes) == 1 and (
            (facets == ("Possible solutions",) and plan.topic == "meaning")
            or re.search(
                r"\b(?:où|where)\b.*\b(?:consult|retrouv|surveill|voir|find|monitor|look|check)",
                chat.prompt,
                re.I,
            )
        ):
            plan = plan.model_copy(update={"topic": "check"})
        if len(facets) == 2:
            plan = plan.model_copy(update={"tool": "diagnose", "topic": "both"})
            route = resolve(chat, plan, chat.history)
    return plan, route
