"""Inspect the Twilio dictionary, collect articles and optionally build a separate index."""

import argparse
import asyncio
import json
from pathlib import Path

import httpx

from app.retrieval.corpus import CACHE, ORIGIN, digest
from app.retrieval.discovery import DICTIONARY, category, dictionary, discover, save
from app.retrieval.encoder import Encoder
from app.retrieval.index import client, ingest, passages


def sources(report: dict) -> list[dict]:
    rows = report["decisions"]
    if any(r["decision"] in {"pending", "failed"} for r in rows):
        raise ValueError("Incomplete article scan. See the manifest and retry.")
    if report["digest"] != digest(report["documents"]):
        raise ValueError("Invalid snapshot")
    return [
        dict(code=r["code"], url=ORIGIN + r["code"], category=category(r["title"]))
        for r in rows
        if r["decision"] == "include"
    ]


async def run(args):
    async with httpx.AsyncClient(timeout=25, follow_redirects=False) as http:
        if args.index:
            raw = args.index.read_text(encoding="utf-8")
        else:
            response = await http.get(DICTIONARY)
            response.raise_for_status()
            raw = response.text
        rows = dictionary(raw)
        if len(rows) < 3000:
            raise ValueError("Dictionary unexpectedly small. Check the upstream format.")
        root = args.output / digest(rows)
        mode = "all" if args.all_products else "filtered"
        scan = args.collect or args.stage
        report = await discover(
            http, rows, root / "articles", exhaustive=args.all_products, collect=scan
        )
    docs = report.pop("documents")
    dest = root / mode / ("scan" if scan else "preview")
    dest.mkdir(parents=True, exist_ok=True)
    save(dest / "manifest.json", report)
    print(len(rows), "entries", report["counts"], dest, flush=True)
    if not scan:
        return
    expected = sources({**report, "documents": docs})
    if not docs:
        raise ValueError("No eligible articles")
    snapshot = dict(digest=report["digest"], documents=docs)
    save(dest / "twilio.json", snapshot)
    print(len(docs), "articles,", len(passages(docs, 256)), "passages")
    if args.stage:
        async with client() as qdrant:
            name, count = await ingest(qdrant, Encoder(), docs, 256, sources=expected)
        receipt = dict(collection=name, passages=count, digest=report["digest"])
        save(dest / "staged.json", receipt)
        print(json.dumps(receipt))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, help="Local copy of errors.md for replay")
    parser.add_argument(
        "--output",
        type=Path,
        default=CACHE / "sms-discovery",
        help="Use a fresh directory to refresh unchanged dictionary entries",
    )
    parser.add_argument("--all-products", action="store_true", help="Inspect every article")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--collect", action="store_true", help="Download and classify articles")
    actions.add_argument(
        "--stage", action="store_true", help="Collect and build a candidate Qdrant collection"
    )
    asyncio.run(run(parser.parse_args()))
