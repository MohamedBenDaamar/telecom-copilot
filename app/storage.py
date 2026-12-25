import os
from contextlib import asynccontextmanager

import httpx
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import create_async_engine


@asynccontextmanager
async def connections():
    url = URL.create(
        "postgresql+asyncpg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        database=os.environ["POSTGRES_DB"],
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.environ.get("POSTGRES_PORT", "5435")),
    )
    engine = create_async_engine(url, pool_pre_ping=True, pool_timeout=1)
    try:
        async with httpx.AsyncClient(
            base_url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"), timeout=1.5
        ) as client:

            async def postgres() -> bool:
                async with engine.connect() as conn:
                    return (await conn.scalar(text("SELECT 1"))) == 1

            async def qdrant() -> bool:
                return (await client.get("/readyz")).status_code == 200

            yield (postgres, qdrant), engine
    finally:
        await engine.dispose()
