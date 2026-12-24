"""Inspect the five highest-scoring passages from the published index."""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.corpus import catalog
from app.retrieval.encoder import Encoder
from app.retrieval.index import client, search


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--category", choices=sorted({r["category"] for r in catalog()}))
    parser.add_argument("--summary", action="store_true", help="Omit passage bodies")
    args = parser.parse_args()
    if not args.query.strip():
        parser.error("Empty query")
    vector = Encoder().encode([args.query], "query")[0]
    async with client() as http:
        hits = await search(http, vector, category=args.category)
    if not hits:
        raise SystemExit("No passages found")
    for rank, hit in enumerate(hits, 1):
        p = hit["payload"]
        print(f"{rank}. {hit['score']:.4f} | {p['category']} | {p['title']} — {p['section']}")
        print(p["source"])
        if not args.summary:
            print(p["content"], "\n")


if __name__ == "__main__":
    asyncio.run(main())
