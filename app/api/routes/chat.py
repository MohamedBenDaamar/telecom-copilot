"""Stream provisional tokens and commit only validated turns."""

import asyncio
import json
import logging
import os
import time
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sse_starlette import EventSourceResponse, ServerSentEvent
from starlette.background import BackgroundTask

from app.schemas.chat import Answer, StoredAnswer, ChatRequest, WorkerRequest
from app.services.streaming import PREFIX, Delta
from app.core.config import worker_address
from app.dialogue import redact
from app.catalogue import catalogue

router = APIRouter(prefix="/api/v1", tags=["Conversation"])
logger = logging.getLogger("uvicorn.error")
FAILURE = "Le service de conversation est indisponible."


class Turn(BaseModel):
    sequence: int
    session_id: UUID
    request_id: UUID
    created_at: datetime
    prompt: str
    parameters: dict
    result: StoredAnswer


@router.get("/sessions/{session_id}/history")
async def history(session_id: UUID, request: Request) -> list[Turn]:
    """Tours enregistrés dans l’ordre de leur insertion. Une session inconnue renvoie []."""
    try:
        rows = await request.app.state.history.read(session_id)
        return [Turn.model_validate(row) for row in rows]
    except Exception as exc:  # noqa: BLE001 — do not expose driver messages or SQL values
        logger.error("History failure %s", type(exc).__name__)
        raise HTTPException(500, FAILURE) from None


@router.delete("/sessions/{session_id}", status_code=204)
async def remove_session(session_id: UUID, request: Request):
    active = request.app.state.active_sessions
    if session_id in active:
        raise HTTPException(409, "Une réponse est en cours.")
    active.add(session_id)
    try:
        await request.app.state.history.remove(session_id)
    except Exception:  # noqa: BLE001 — avoid exposing driver details
        raise HTTPException(500, FAILURE) from None
    finally:
        active.discard(session_id)


async def connect_worker():
    return await asyncio.wait_for(
        asyncio.open_connection(
            *worker_address(),
            limit=512 * 1024,
        ),
        timeout=3,
    )


async def worker_ready() -> bool:
    reader, writer = await connect_worker()
    try:
        writer.write(b'{"probe":"ready"}\n')
        await writer.drain()
        expected = os.getenv("CHAT_COLLECTION", "development").encode()
        return bool(expected) and (await reader.readline()).strip() == expected
    finally:
        writer.close()
        await writer.wait_closed()


def event(name, **payload):
    return ServerSentEvent(
        event=name, data=json.dumps(payload, ensure_ascii=False, allow_nan=False)
    )


@router.post(
    "/chat/stream",
    response_class=EventSourceResponse,
    responses={
        200: {
            "description": "Flux SSE de réponse validée",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        },
        409: {"description": "Une autre opération est en cours dans la session"},
        500: {"description": "Stockage ou moteur indisponible avant ouverture du flux"},
    },
)
async def chat_stream(chat: ChatRequest, request: Request):
    """Le flux token provisoire précède les sources. Une correction remplace tout le brouillon.
    Seul done confirme la sauvegarde. Une erreur ou une annulation invalide le brouillon.
    """
    started = time.perf_counter()
    request_id = uuid4()
    ids = {"session_id": str(chat.session_id), "request_id": str(request_id)}
    active = request.app.state.active_sessions
    if chat.session_id in active:
        raise HTTPException(409, "Une réponse est déjà en cours dans cette conversation.")
    chat = chat.model_copy(update={"prompt": redact(chat.prompt)})
    active.add(chat.session_id)
    try:
        store = request.app.state.history
        postgres, _ = request.app.state.checks
        if not await asyncio.wait_for(postgres(), timeout=2):
            raise ConnectionError
        recent = await asyncio.wait_for(store.recent(chat.session_id), timeout=3)
        internal = WorkerRequest(**chat.model_dump(), history=list(recent))
        reader, writer = await connect_worker()
    except asyncio.CancelledError:
        active.discard(chat.session_id)
        raise
    except Exception as exc:  # noqa: BLE001 — sanitize pre-stream failures
        active.discard(chat.session_id)
        logger.error("Chat %s unavailable %s", request_id, type(exc).__name__)
        raise HTTPException(500, FAILURE) from None

    def elapsed():
        return round((time.perf_counter() - started) * 1000, 3)

    closed = False

    def release():
        nonlocal closed
        if not closed:
            closed = True
            active.discard(chat.session_id)
            writer.close()

    async def events():
        try:
            yield event("status", **ids, phase="preparing")
            payload = {"request_id": str(request_id), "chat": internal.model_dump(mode="json")}
            writer.write(json.dumps(payload).encode() + b"\n")
            await writer.drain()
            first_public_ms = None
            draft = ""
            while True:
                line = await asyncio.wait_for(reader.readline(), timeout=185)
                if line.startswith(PREFIX):
                    delta = Delta.model_validate_json(line[len(PREFIX) :])
                    draft += delta.text
                    if len(draft) > 24000:
                        raise ValueError("Draft too long")
                    if first_public_ms is None:
                        first_public_ms = elapsed()
                    yield event("token", text=delta.text, provisional=True)
                    continue
                if line.strip() not in (
                    b"loading",
                    b"planning",
                    b"generating",
                    b"reranking",
                    b"retrieving",
                ):
                    break
                yield event("status", **ids, phase=line.decode().strip())
            result = Answer.model_validate_json(line)
            if result.retrieved > chat.top_k or any(
                (chat.filters.code and c.code != chat.filters.code)
                or (
                    chat.filters.category
                    and catalogue().get(c.code, {}).get("category") != chat.filters.category
                )
                for c in result.citations
            ):
                raise ValueError("Evidence outside requested scope")
            validated_ms = elapsed()
            yield event("sources", sources=[c.model_dump(mode="json") for c in result.citations])
            if not draft:
                # Structured catalogue data or a terminal refusal has no model token stream.
                first_public_ms = elapsed()
                yield event("token", text=result.answer, provisional=False)
            elif draft != result.answer:
                yield event("correction", text=result.answer)
            await asyncio.sleep(0)
            await store.save(request_id, chat, result)
            yield event(
                "done",
                **ids,
                status=result.status,
                answer=result.answer,
                ranking=[r.model_dump(mode="json") for r in result.ranking],
                abstention_reason=result.abstention_reason,
                retrieved=result.retrieved,
                route=result.route.model_dump() if result.route else None,
                notice=result.notice,
                prompt=chat.prompt,
                parameters=chat.model_dump(include={"filters", "top_k"}),
                timing_ms={
                    "planning": result.planning_ms,
                    "retrieval": result.retrieval_ms,
                    "model_first_raw_token": result.raw_first_token_ms,
                    "generation": result.generation_ms,
                    "validation": result.validation_ms,
                    "validated": validated_ms,
                    "first_public_token": first_public_ms,
                    "total": elapsed(),
                },
            )
        except asyncio.CancelledError:
            logger.info("Chat %s cancelled", request_id)
            raise
        except Exception as exc:  # noqa: BLE001 — headers have already been sent
            logger.error("Chat %s failed %s", request_id, type(exc).__name__)
            yield event("error", **ids, code=500, detail=FAILURE)
        finally:
            release()

    async def close_worker():
        release()

    return EventSourceResponse(events(), send_timeout=10, background=BackgroundTask(close_worker))
