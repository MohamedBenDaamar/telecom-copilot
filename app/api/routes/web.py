"""Opt-in, non-persistent web supplement to a specific outside-scope turn."""

import asyncio
import json
import os
from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.api.routes.chat import connect_worker
from app.services.web import Source, WebResult, WebTask, public_query, search, selected

router = APIRouter(prefix="/api/v1", tags=["Web"])


class ExternalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    request_id: UUID
    question: str = Field(min_length=1, max_length=350)


class ExternalAnswer(BaseModel):
    answer: str | None
    sources: list[Source]
    searched_at: datetime


async def ask_worker(task: WebTask) -> WebResult:
    reader, writer = await connect_worker()
    try:
        payload = {"request_id": str(uuid4()), "web": task.model_dump(mode="json")}
        writer.write(json.dumps(payload).encode() + b"\n")
        await writer.drain()
        return WebResult.model_validate_json(await asyncio.wait_for(reader.readline(), timeout=120))
    finally:
        writer.close()


@router.post("/web")
async def web_answer(body: ExternalRequest, request: Request) -> ExternalAnswer:
    if os.getenv("WEB_SEARCH_ENABLED") != "1":
        raise HTTPException(404, "Recherche Web désactivée.")
    if not public_query(body.question):
        raise HTTPException(422, "Question non partageable.")
    rows = await request.app.state.history.read(body.session_id)
    turn = next((t for t in rows if str(t["request_id"]) == str(body.request_id)), None)
    if (
        not turn
        or turn["prompt"] != body.question
        or (turn["result"].get("route") or {}).get("tool") != "outside"
    ):
        raise HTTPException(403, "Question externe requise.")
    now = datetime.now(timezone.utc)
    try:
        async with httpx.AsyncClient(
            base_url="http://websearch:8080", timeout=12, trust_env=False
        ) as client:
            sources = await search(client, body.question)
        if not sources:
            return ExternalAnswer(answer=None, sources=[], searched_at=now)
        task = WebTask(
            question=body.question,
            today=now.date(),
            snippets=[f"{s.title} — {s.excerpt}" for s in sources],
        )
        summary = (await ask_worker(task)).summary
        if not summary:
            return ExternalAnswer(answer=None, sources=sources, searched_at=now)
        return ExternalAnswer(
            answer=summary.answer,
            sources=[sources[i] for i in selected(summary, len(sources))],
            searched_at=now,
        )
    except (OSError, ValueError, httpx.HTTPError) as exc:
        raise HTTPException(503, "Recherche indisponible.") from exc
