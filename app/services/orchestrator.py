"""Resolve model plans against explicit filters and the verified catalogue."""

from app.dialogue import Plan, Route, plan_turn, resolve
from app.schemas.chat import WorkerRequest


def select_tool(chat: WorkerRequest, model) -> tuple[Plan, Route]:
    plan = plan_turn(chat.prompt, chat.history, model)
    route = resolve(chat, plan, chat.history)
    if route.tool == "lookup" and not route.missing:
        route = route.model_copy(update={"tool": "diagnose"})
    return plan, route
