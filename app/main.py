import asyncio
import os
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from app.api.exceptions import register_errors
from app.api.routes.chat import router, worker_ready
from app.repositories.history import History
from app.api.routes.web import router as web_router
from app.catalogue import catalogue
from pydantic import BaseModel, HttpUrl, TypeAdapter

Check = Callable[[], Awaitable[bool]]
SAMPLE = Path(__file__).resolve().parents[1] / "data/raw/twilio_sample.json"


class Incident(BaseModel):
    doc_id: str
    code: str
    title: str
    category: str
    source: HttpUrl
    section: str
    content: str
    language: Literal["fr"]
    kind: Literal["editorial_summary"]


class Readiness(BaseModel):
    status: Literal["ready", "degraded"]
    postgres: bool
    qdrant: bool
    worker: bool | None = None
    index: bool | None = None


async def probe(check: Check, timeout: float) -> bool:
    try:
        return await asyncio.wait_for(check(), timeout=timeout)
    except Exception:  # noqa: BLE001 — isolate third-party failures at the probe boundary
        # Driver errors may contain credentials. Never expose them via the probe.
        return False


def create_app(checks: tuple[Check, Check] | None = None, timeout: float = 2.0) -> FastAPI:
    examples = TypeAdapter(list[Incident]).validate_json(SAMPLE.read_bytes())

    @asynccontextmanager
    async def lifespan(api: FastAPI):
        if checks is not None:
            api.state.checks = checks
            yield
            return
        from app.storage import connections

        async with connections() as (live_checks, engine):
            api.state.checks = live_checks
            api.state.history = History(engine)
            await api.state.history.initialize()
            yield

    api = FastAPI(title="TelecomCopilot", version="0.2.0", lifespan=lifespan)
    register_errors(api)

    web_port = int(os.getenv("WEB_PORT", "3000"))
    api.add_middleware(
        CORSMiddleware,
        allow_origins=[f"http://{host}:{web_port}" for host in ("127.0.0.1", "localhost")],
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )
    api.state.active_sessions = set()
    api.include_router(router)
    api.include_router(web_router)

    @api.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.get("/ready", responses={503: {"model": Readiness}}, response_model_exclude_none=True)
    async def ready(response: Response) -> Readiness:
        probes = list(api.state.checks)
        if os.getenv("CHAT_COLLECTION"):
            probes.append(worker_ready)
        states = await asyncio.gather(*(probe(check, timeout) for check in probes))
        ok = all(states)
        if not ok:
            response.status_code = 503
        return Readiness(
            status="ready" if ok else "degraded",
            postgres=states[0],
            qdrant=states[1],
            worker=states[2] if len(states) > 2 else None,
        )

    async def index_available() -> bool:
        from app.retrieval.index import ALIAS, api as query, client
        from app.catalogue import verified_passages

        async with client() as http:
            details = await query(
                http, "POST", f"/collections/{ALIAS}/points/count", {"exact": True}
            )
            return details["count"] == len(verified_passages())

    @api.get("/api/v1/services", response_model_exclude_none=True)
    async def services() -> Readiness:
        pg, db, worker, index = await asyncio.gather(
            *(probe(check, timeout) for check in (*api.state.checks, worker_ready, index_available))
        )
        return Readiness(
            status="ready" if pg and db and worker and index else "degraded",
            postgres=pg,
            qdrant=db,
            worker=worker,
            index=index,
        )

    @api.get("/api/v1/catalogue")
    async def get_catalogue() -> list[dict]:
        """Fiches de la version publiée, avec titre, description et extrait original."""
        return list(catalogue().values())

    @api.get("/api/v1/examples")
    async def get_examples() -> list[Incident]:
        return examples

    return api


app = create_app()
