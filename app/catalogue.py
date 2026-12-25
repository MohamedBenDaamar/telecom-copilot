"""Localised document metadata. Diagnostics use the original evidence, never the summaries."""

import csv
import json
from pathlib import Path
from functools import lru_cache

from app.retrieval.corpus import digest
from app.generation import complete_context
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
    docs = snapshot()
    sections = {
        (doc["source"], s["section"]): s["content"] for doc in docs for s in doc["sections"]
    }
    return {h["id"]: complete_context(h, sections)["payload"] for h in passages(docs, 256)}


@lru_cache(maxsize=1)
def catalogue() -> dict[str, dict]:
    docs = snapshot()
    with (ROOT / "catalogue.fr.csv").open(encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream, delimiter=";"))
    openings = {
        p["payload"]["code"]: p
        for p in passages(docs, 256)
        if p["payload"]["section"] == "Description" and not p["payload"]["offset"]
    }
    if len(entries) != len(docs) or {e["code"] for e in entries} != set(openings):
        raise ValueError("Document translations and snapshot differ")
    result = {}
    for e in entries:
        code = e["code"]
        p = openings[code]
        source = p["payload"]
        if source["source"] != f"https://www.twilio.com/docs/api/errors/{code}":
            raise ValueError("Invalid document link")
        result[code] = dict(
            code=code,
            title=e["label"],
            scope=e["scope"],
            content=e["summary"],
            category=source["category"],
            source=source["source"],
            passage_id=p["id"],
            original_title=source["title"],
            excerpt=source["content"],
        )
    return result
