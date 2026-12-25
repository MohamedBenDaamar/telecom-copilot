from sqlalchemy import BigInteger, Column, DateTime, Identity, MetaData, Table, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB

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
