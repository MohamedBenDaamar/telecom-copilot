"""Collect, encode and publish the SMS reference collection."""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.benchmark import SIZES, benchmark
from app.retrieval.corpus import collect
from app.retrieval.encoder import Encoder
from app.retrieval.index import ALIAS, client, ingest, publish


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Fetch articles again")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--benchmark", action="store_true", help="Compare both sizes and publish the winner"
    )
    mode.add_argument("--size", type=int, choices=SIZES, default=512)
    args = parser.parse_args()
    docs = await collect(args.refresh)
    model = Encoder()
    async with client() as http:
        if args.benchmark:
            result = await benchmark(http, model, docs)
            print(f"{ALIAS}: {result['selected']} characters, {result['reindexed']} passages")
        else:
            name, count = await ingest(http, model, docs, args.size)
            await publish(http, name)
            print(f"{ALIAS} -> {name}: {len(docs)} documents, {count} passages")


if __name__ == "__main__":
    asyncio.run(main())
