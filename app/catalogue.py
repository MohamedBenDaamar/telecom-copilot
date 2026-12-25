"""Build the public catalogue and the evidence registry from the same immutable snapshot."""

import json
from pathlib import Path
from functools import lru_cache

from app.retrieval.corpus import digest
from app.retrieval.index import passages

ROOT = Path(__file__).resolve().parents[1] / "deployment"


@lru_cache(maxsize=1)
def snapshot() -> list[dict]:
    saved = json.loads((ROOT / "twilio.json").read_text(encoding="utf-8"))
    docs = saved["documents"]
    if digest(docs) != saved["digest"]:
        raise ValueError("Snapshot integrity failure")
    return docs


@lru_cache(maxsize=1)
def verified_passages() -> dict[str, dict]:
    return {h["id"]: h["payload"] for h in passages(snapshot(), 256)}


def build_catalogue(docs: list[dict]) -> dict[str, dict]:
    openings = {
        p["payload"]["code"]: p
        for p in passages(docs, 256)
        if p["payload"]["section"] == "Description" and not p["payload"]["offset"]
    }
    if len(openings) != len(docs):
        raise ValueError("Each document needs its own code and description")
    result = {}
    for doc in sorted(docs, key=lambda d: d["code"]):
        code = doc["code"]
        p = openings[code]
        source = p["payload"]
        if source["source"] != f"https://www.twilio.com/docs/api/errors/{code}":
            raise ValueError("Invalid document link")
        result[code] = dict(
            code=code,
            title=source["title"].removeprefix(code + ": ").strip(),
            scope=source["category"],
            content=next(s["content"] for s in doc["sections"] if s["section"] == "Description"),
            category=source["category"],
            source=source["source"],
            passage_id=p["id"],
            original_title=source["title"],
            excerpt=source["content"],
        )
    return result


@lru_cache(maxsize=1)
def catalogue() -> dict[str, dict]:
    return build_catalogue(snapshot())
