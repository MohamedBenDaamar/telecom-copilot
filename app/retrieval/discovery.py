"""Discover candidate articles from Twilio's public dictionary without a code allowlist."""

import asyncio
import json
import re
from collections import Counter
from pathlib import Path

import httpx

from .corpus import ORIGIN, digest, html_to_markdown, parse

DICTIONARY = ORIGIN.rstrip("/") + ".md"
ROW = re.compile(
    r"\|\s*\[([0-9]{3,6})\]\((?:https://www\.twilio\.com|www\.twilio\.com)?"
    r"/docs/api/errors/\1(?:\.md)?\)\s*\|\s*(ERROR|WARNING)\s*(.*?)"
    r"<br\s*/?>\s*(.+?)\s*\|"
)
DIRECT = re.compile(r"\b(?:sms|text messages?|text messaging|10dlc|a2p|short codes?)\b", re.I)
SHARED = re.compile(
    r"\b(?:messaging service|messagingservicesid|message body|sender id|messaging geo permissions|"
    r"unsubscribed recipient|opt[- ]out|handset|message sid|carrier filtering|"
    r"message filtered|message blocked|message segment|inbound segment|inbound message|"
    r"outbound message|message scheduling|messaging status callbacks|mobile subscriber|carrier limit)\b",
    re.I,
)
OTHER = re.compile(
    r"\b(?:mms|whatsapp|rcs|non[- ]sms|messenger|voice|email|push notification|video|chat)\b",
    re.I,
)
CATEGORIES = (
    ("capacite", r"rate limit|queue|throughput|daily|capacity|congestion"),
    ("filtrage", r"filter|block|opt[- ]out|unsubscri|spam|consent|loop"),
    ("expediteur", r"sender|from\b|registration|campaign|toll.free|10dlc|short code"),
    ("compte", r"account|price|balance|permission|trial"),
    ("destination", r"recipient|destination|handset|landline|mobile number|carrier"),
)


def dictionary(raw: str) -> list[dict]:
    rows: dict[str, dict] = {}
    if not raw.rstrip().endswith("[Back to top](#)"):
        raise ValueError("Missing dictionary footer")
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.match(r"\|\s*(?:Code\s*\||:?-+)", line):
            continue
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"Unexpected dictionary row: {line[:80]}")
        code, level, product, title = match.groups()
        if code in rows:
            raise ValueError(f"Duplicate code {code}")
        rows[code] = dict(code=code, level=level, product=product.strip(), title=title)
    if not rows:
        raise ValueError("Empty dictionary")
    return list(rows.values())


def messaging(row: dict) -> bool:
    return bool(re.search(r"\b(?:Branded Comms|Messaging)\b", row["product"], re.I))


def candidate(row: dict) -> bool:
    return messaging(row) or bool(DIRECT.search(row["title"]) or SHARED.search(row["title"]))


def classify(row: dict, doc: dict) -> tuple[str, str]:
    """Use article evidence, keeping cross-channel and unclear cases out of the index."""
    description = next((s["content"] for s in doc["sections"] if s["section"] == "Description"), "")
    if not description:
        return "review", "missing_description"
    topic = doc["title"] + " " + description
    text = topic + " " + " ".join(s["content"] for s in doc["sections"])
    if re.search(r"\bnon[- ]sms\b", topic, re.I):
        return "review", "non_sms"
    if OTHER.search(doc["title"]) and not DIRECT.search(doc["title"]):
        return "review", "other_channel"
    if OTHER.search(topic) and not DIRECT.search(topic):
        return "review", "other_channel"
    if DIRECT.search(topic) and not (
        messaging(row) or DIRECT.search(doc["title"]) or not row["product"]
    ):
        return "review", "cross_product"
    if DIRECT.search(topic):
        return "include", "explicit_sms_scope"
    if messaging(row) and (SHARED.search(topic) or DIRECT.search(text)):
        return "include", "messaging_evidence"
    if candidate(row) or DIRECT.search(text):
        return "review", "ambiguous"
    return "exclude", "no_sms_signal"


def category(title: str) -> str:
    return next((key for key, pattern in CATEGORIES if re.search(pattern, title, re.I)), "message")


def save(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


async def article(http: httpx.AsyncClient, row: dict, folder: Path) -> dict:
    code = row["code"]
    source = dict(code=code, url=ORIGIN + code, category=category(row["title"]))
    path = folder / f"{code}.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        doc = saved["document"]
        if (
            saved["digest"] != digest(doc)
            or doc["source"] != source["url"]
            or doc["code"] != code
            or doc["doc_id"] != f"twilio-{code}"
        ):
            raise ValueError(f"Invalid cached article {code}")
        return dict(doc, category=source["category"])
    for suffix in (".md", ""):
        try:
            response = await http.get(source["url"] + suffix)
            response.raise_for_status()
            raw = response.text
            if "html" in response.headers.get("content-type", ""):
                raw = html_to_markdown(raw)
            doc = parse(source, raw)
            save(path, dict(digest=digest(doc), document=doc))
            return doc
        except (ValueError, httpx.HTTPStatusError) as exc:
            if not suffix or (
                isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (429, 503)
            ):
                raise
    raise RuntimeError("Article lookup failed")


async def discover(
    http: httpx.AsyncClient,
    rows: list[dict],
    folder: Path,
    *,
    exhaustive: bool,
    collect: bool,
    delay: float = 0.35,
) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    decisions = []
    docs = []
    for row in rows:
        state, reason = "skip", "index_filter"
        if exhaustive or candidate(row):
            state, reason = "pending", "article_required"
            if collect:
                try:
                    if not (folder / f"{row['code']}.json").exists():
                        await asyncio.sleep(delay)
                    doc = await article(http, row, folder)
                    state, reason = classify(row, doc)
                    if state == "include":
                        docs.append(doc)
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code in (429, 503):
                        raise
                    state, reason = "failed", f"http_{exc.response.status_code}"
                except httpx.RequestError as exc:
                    raise RuntimeError(
                        f"Interrupted at {row['code']}. Resume with the same cache."
                    ) from exc
                except ValueError as exc:
                    state, reason = "failed", str(exc)
        decisions.append(dict(**row, decision=state, reason=reason))
        if len(decisions) % 50 == 0 and collect:
            print(f"{len(decisions)}/{len(rows)} entries checked, {len(docs)} selected", flush=True)
    counts = Counter(d["decision"] for d in decisions)
    return dict(
        dictionary_digest=digest(rows),
        exhaustive=exhaustive,
        counts=dict(counts),
        decisions=decisions,
        documents=docs,
        digest=digest(docs),
    )
