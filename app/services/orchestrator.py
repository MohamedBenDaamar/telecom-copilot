"""Interpret a turn with a bounded, read-only plan. Never dispatch arbitrary model text."""

from app.dialogue import Plan, Route, plan_turn, resolve
from app.schemas.chat import WorkerRequest


def select_tool(chat: WorkerRequest, model) -> tuple[Plan, Route]:
    plan = plan_turn(chat.prompt, chat.history, model)
    route = resolve(chat, plan, chat.history)
    if route.tool == "lookup" and not route.missing:
        # Even a single bare code requires retrieval and a grounded explanation.
        route = route.model_copy(update={"tool": "diagnose"})
        if plan.topic == "specific":
            plan = plan.model_copy(update={"topic": "meaning"})
    return plan, route
