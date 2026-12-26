"""Collect Twilio articles, keeping headings and a versioned local snapshot."""

import asyncio
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx

DATA = Path(__file__).resolve().parents[2] / "data"
CACHE = DATA / "cache"
SNAPSHOT = CACHE / "twilio.json"
ORIGIN = "https://www.twilio.com/docs/api/errors/"


def catalog():
    with (DATA / "sources.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows or len({r["code"] for r in rows}) != len(rows):
        raise ValueError("Empty catalog or duplicate code")
    for row in rows:
        if not re.fullmatch(r"\d{5}", row["code"]) or row["url"] != ORIGIN + row["code"]:
            raise ValueError("Unexpected source in catalog")
    return rows


def clean(line):
    line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
    line = re.sub(r"<[^>]*>", " ", line)
    line = re.sub(r"^[ *+•-]+", "", line)
    return " ".join(line.replace("**", "").replace(chr(96), "").split())


def html_to_markdown(raw):
    from bs4 import BeautifulSoup, Tag

    soup = BeautifulSoup(raw, "html.parser")
    for node in soup.select("script,style,nav,footer,aside,button,svg"):
        node.decompose()
    lines = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
        if not isinstance(tag, Tag) or not tag.name:
            continue
        if tag.name in {"p", "li"} and tag.find_parent("li"):
            continue
        prefix = "#" * int(tag.name[1]) + " " if tag.name.startswith("h") else ""
        lines.append(prefix + tag.get_text(" ", strip=True))
    return "\n".join(lines)


def parse(row, raw):
    code = row["code"]
    heading = re.search(rf"^#{{1,2}}\s+([^\n]*\b{code}\b[^\n]*)$", raw, re.M)
    if not heading:
        raise ValueError(f"{code}: missing matching article title")
    section = ""
    parts: dict[str, list[str]] = {}
    seen = set()
    for line in raw[heading.end() :].splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            label = clean(line.lstrip("#")).strip(": ")
            if re.search("additional resources|need some help|related links|see also", label, re.I):
                break
            section = label
            continue
        if not section or line.startswith(("import ", "export ", chr(96) * 3, ":::")):
            continue
        value = clean(line)
        if value and value not in seen and value not in {"---", "Messaging", "Error", "Warning"}:
            parts.setdefault(section, []).append(value)
            seen.add(value)
    sections = [{"section": key, "content": "\n".join(values)} for key, values in parts.items()]
    if sum(len(s["content"]) for s in sections) < 30:
        raise ValueError(f"{code}: empty article")
    return {
        "doc_id": f"twilio-{code}",
        "code": code,
        "title": clean(heading[1]),
        "category": row["category"],
        "source": row["url"],
        "sections": sections,
    }


def digest(docs):
    return hashlib.sha256(json.dumps(docs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def verify(docs, *, sources=None):
    rows = catalog() if sources is None else sources
    expected = [(r["code"], r["url"], r["category"]) for r in rows]
    if not expected or len({code for code, _, _ in expected}) != len(expected):
        raise ValueError("Empty or duplicate source list")
    for code, url, _ in expected:
        if not re.fullmatch(r"[0-9]{3,6}", code) or url != ORIGIN + code:
            raise ValueError("Unexpected article URL")
    if [(d["code"], d["source"], d["category"]) for d in docs] != expected:
        raise ValueError("Catalog and snapshot differ")
    for d in docs:
        if not d["sections"] or not all(s["content"].strip() for s in d["sections"]):
            raise ValueError("Missing section body")


async def collect(refresh=False):
    if SNAPSHOT.exists() and not refresh:
        saved = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        verify(saved["documents"])
        if saved["digest"] != digest(saved["documents"]):
            raise ValueError("Corrupt corpus snapshot")
        return saved["documents"]
    limit = asyncio.Semaphore(3)
    async with httpx.AsyncClient(timeout=25, follow_redirects=True) as client:

        async def one(row):
            async with limit:
                reasons = []
                for suffix in (".md", "", ".md"):
                    try:
                        response = await client.get(row["url"] + suffix)
                        response.raise_for_status()
                        body = response.text
                        if "html" in response.headers.get("content-type", ""):
                            body = await asyncio.to_thread(html_to_markdown, body)
                        doc = parse(row, body)
                        print(
                            "SOURCE",
                            doc["code"],
                            len(doc["sections"]),
                            sum(len(x["content"]) for x in doc["sections"]),
                            flush=True,
                        )
                        return doc
                    except (httpx.HTTPError, ValueError) as exc:
                        reasons.append(str(exc)[:95])
                        await asyncio.sleep(1)
                raise ValueError(f"{row['code']}: {reasons}")

        results = await asyncio.gather(*(one(r) for r in catalog()), return_exceptions=True)
    failures = [str(r) for r in results if isinstance(r, BaseException)]
    if failures:
        raise RuntimeError("Incomplete corpus. " + " | ".join(failures))
    docs = [r for r in results if isinstance(r, dict)]
    verify(docs)
    CACHE.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "digest": digest(docs),
        "documents": docs,
    }
    tmp = SNAPSHOT.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SNAPSHOT)
    return docs


if __name__ == "__main__":
    documents = asyncio.run(collect(refresh=True))
    print("CORPUS", len(documents), digest(documents))
