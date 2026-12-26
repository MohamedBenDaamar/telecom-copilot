"""Build content-addressed collections and publish only verified snapshots."""

import asyncio
import os
import uuid

import httpx

from .corpus import digest, verify
from .encoder import DIM, REVISION

ALIAS = "sms_current"
OVERLAP = 64
BATCH = 64


def split(text: str, size: int, overlap: int = OVERLAP):
    """Prefer full words, break long tokens if necessary, never cross a section."""
    if not 0 <= overlap < size:
        raise ValueError("Need 0 <= overlap < size")
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            lower = start + max(size * 3 // 4, overlap + 1)
            cut = max(text.rfind(" ", lower, end), text.rfind("\n", lower, end))
            if cut > start:
                end = cut
        if text[start:end].strip():
            yield start, text[start:end]
        if end == len(text):
            break
        start = end - overlap


def passages(documents: list[dict], size: int) -> list[dict]:
    items = []
    for doc in documents:
        common = {k: doc[k] for k in ("doc_id", "code", "source", "category", "title")}
        for part in doc["sections"]:
            for offset, value in split(part["content"], size):
                payload = dict(common, section=part["section"], content=value, offset=offset)
                key = str(uuid.uuid5(uuid.NAMESPACE_URL, digest(payload)))
                items.append({"id": key, "payload": {**payload, "chunk_id": key}})
    if len({p["id"] for p in items}) != len(items):
        raise ValueError("Duplicate passage ID")
    return items


def input_text(item: dict) -> str:
    p = item["payload"]
    return f"{p['title']} | {p['section']}\n{p['content']}"


def client():
    return httpx.AsyncClient(base_url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"), timeout=45)


async def api(http, method, path, body=None):
    response = await http.request(method, path, json=body)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "ok":
        raise RuntimeError(f"Qdrant operation failed at {path}")
    return payload["result"]


async def inventory(http, name):
    """Scroll instead of trusting an approximate count."""
    result = {}
    offset = None
    while True:
        params = {"limit": 128, "with_payload": True, "with_vector": False}
        if offset is not None:
            params["offset"] = offset
        page = await api(http, "POST", f"/collections/{name}/points/scroll", params)
        for point in page["points"]:
            result[point["id"]] = point["payload"]
        offset = page["next_page_offset"]
        if offset is None:
            return result


async def ingest(http, model, docs, size, *, sources=None):
    verify(docs, sources=sources)
    items = passages(docs, size)
    expected = {item["id"]: item["payload"] for item in items}
    version = digest([REVISION, "passage-v1", expected])[:20]
    prefix = "sms" if sources is None else "sms_candidate"
    name = f"{prefix}_{size}_{version}"
    base = f"/collections/{name}"
    info = await http.get(base)
    if info.status_code == 404:
        await api(
            http,
            "PUT",
            base,
            {
                "vectors": {"size": DIM, "distance": "Cosine"},
                "hnsw_config": {"m": 16, "ef_construct": 100},
            },
        )
        needs_index = True
    else:
        info.raise_for_status()
        needs_index = "category" not in info.json()["result"].get("payload_schema", {})
    if needs_index:
        await api(
            http,
            "PUT",
            base + "/index?wait=true",
            {"field_name": "category", "field_schema": "keyword"},
        )
    for start in range(0, len(items), BATCH):
        batch = items[start : start + BATCH]
        vectors = await asyncio.to_thread(model.encode, [input_text(p) for p in batch], "passage")
        points = [dict(p, vector=v) for p, v in zip(batch, vectors, strict=True)]
        receipt = await api(http, "PUT", base + "/points?wait=true", {"points": points})
        if receipt["status"] != "completed":
            raise RuntimeError("Incomplete Qdrant write")
    observed = await inventory(http, name)
    if observed != expected:
        raise RuntimeError("Qdrant IDs or payloads differ from the source snapshot")
    return name, len(observed)


async def publish(http, name):
    aliases = (await api(http, "GET", "/aliases"))["aliases"]
    current = next((a["collection_name"] for a in aliases if a["alias_name"] == ALIAS), None)
    if current == name:
        return
    actions = []
    if current:
        actions.append({"delete_alias": {"alias_name": ALIAS}})
    actions.append({"create_alias": {"collection_name": name, "alias_name": ALIAS}})
    await api(http, "POST", "/collections/aliases", {"actions": actions})


async def search(http, vector, *, name=ALIAS, category=None, code=None, limit=5):
    body = {"query": vector, "limit": limit, "with_payload": True, "with_vector": False}
    conditions = [
        {"key": key, "match": {"value": value}}
        for key, value in (("category", category), ("code", code))
        if value
    ]
    if conditions:
        body["filter"] = {"must": conditions}
    result = await api(http, "POST", f"/collections/{name}/points/query", body)
    return result["points"]
