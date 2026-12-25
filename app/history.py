"""Each committed turn includes the exact cited passages as they appeared at answer time."""

from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Identity,
    MetaData,
    Table,
    Text,
    Uuid,
    func,
    insert,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncEngine

from app.chat_models import Answer, ChatRequest

metadata = MetaData()
turns = Table(
    "chat_turns",
    metadata,
    Column("sequence", BigInteger, Identity(), primary_key=True),
    Column("request_id", Uuid, unique=True, nullable=False),
    Column("session_id", Uuid, index=True, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    Column("prompt", Text, nullable=False),
    Column("parameters", JSONB, nullable=False),
    Column("result", JSONB, nullable=False),
)


class History:
    def __init__(self, engine: AsyncEngine):
        self.engine = engine

    async def initialize(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(metadata.create_all)

    async def save(self, request_id: UUID, chat: ChatRequest, result: Answer):
        async with self.engine.begin() as conn:
            await conn.execute(
                insert(turns).values(
                    request_id=request_id,
                    session_id=chat.session_id,
                    prompt=chat.prompt,
                    parameters=chat.model_dump(mode="json", include={"top_k", "filters"}),
                    result=result.model_dump(mode="json"),
                )
            )

    async def read(self, session_id: UUID):
        query = select(turns).where(turns.c.session_id == session_id).order_by(turns.c.sequence)
        async with self.engine.connect() as conn:
            return [dict(row) for row in (await conn.execute(query)).mappings()]
