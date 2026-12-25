"""Verify a browser receipt against the live production databases before and after restart."""

import argparse
import asyncio
import json
from pathlib import Path

import httpx

from app.schemas.chat import Answer
from app.generation import complete_context
from app.retrieval.corpus import digest
from app.retrieval.index import ALIAS, inventory, passages
from scripts.production import read_snapshot


async def inspect(receipt, api, qdrant):
    ready = (await api.get("/ready")).raise_for_status().json()
    if not all(ready.get(name) for name in ("worker", "postgres", "qdrant")):
        raise ValueError("Production dependencies are unavailable")
    docs = read_snapshot()
    expected = {p["id"]: p["payload"] for p in passages(docs, 256)}
    observed = await inventory(qdrant, ALIAS)
    if observed != expected:
        raise ValueError("Stored passages differ from frozen snapshot")
    sections = {
        (doc["source"], part["section"]): part["content"]
        for doc in docs
        for part in doc["sections"]
    }
    first, stopped, outside = receipt["posts"]
    cancelled = receipt["cancelled"]["id"]
    if first["session_id"] != stopped["session_id"] or first["session_id"] == outside["session_id"]:
        raise ValueError("Unexpected browser sessions")
    histories = []
    for request, result, status in (
        (first, receipt["comparison"]["result"], "answered"),
        (outside, receipt["outside"], "abstained"),
    ):
        rows = (
            (await api.get(f"/api/v1/sessions/{request['session_id']}/history"))
            .raise_for_status()
            .json()
        )
        if len(rows) != 1 or rows[0]["request_id"] == cancelled:
            raise ValueError("Missing turn or partial cancellation saved")
        row = rows[0]
        if row["prompt"] != request["prompt"] or row["result"] != result:
            raise ValueError("History differs from receipt")
        answer = Answer.model_validate(result)
        if answer.status != status and not (
            status == "abstained"
            and answer.status == "guidance"
            and answer.route
            and answer.route.tool == "outside"
            and not answer.citations
        ):
            raise ValueError("Unexpected outcome")
        for c in answer.citations:
            hit = {"payload": observed[str(c.passage_id)]}
            payload = (
                hit["payload"] if answer.ranking else complete_context(hit, sections)["payload"]
            )
            if any(
                getattr(c, k) != payload[k]
                for k in ("code", "source", "title", "section", "content")
            ):
                raise ValueError("Citation differs from indexed evidence")
        histories.append(row)
    if histories[0]["request_id"] != receipt["comparison"]["done"]["request_id"]:
        raise ValueError("Unexpected request ID")
    return {
        "history_sha256": digest(histories),
        "inventory_sha256": digest(observed),
        "points": len(observed),
        "request_ids": [r["request_id"] for r in histories],
        "citations": [c["passage_id"] for c in histories[0]["result"]["citations"]],
        "cancelled_absent": cancelled,
    }


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    async with (
        httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False) as api,
        httpx.AsyncClient(base_url="http://127.0.0.1:16333", trust_env=False) as qdrant,
    ):
        result = await inspect(json.loads(args.receipt.read_text()), api, qdrant)
    if args.compare and result != json.loads(args.compare.read_text()):
        raise SystemExit("Production state changed")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
