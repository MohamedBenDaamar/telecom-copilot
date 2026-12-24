"""Fixed development set for the segmentation experiment."""

import asyncio
import json
import math
import platform
import statistics
import time

from .corpus import CACHE, DATA, digest
from .encoder import DIM, MODEL, REVISION
from .index import BATCH, OVERLAP, api, ingest, publish, search

SIZES = (256, 512)


def metrics(expected, found):
    targets = set(expected)
    rank = next((i for i, code in enumerate(found[:5], 1) if code in targets), None)
    return {
        "recall": len(targets.intersection(found[:5])) / len(targets),
        "rank": rank,
        "rr": 1 / rank if rank else 0,
    }


def winner(rows):
    return max(rows, key=lambda r: (r["recall_at_5"], r["mrr_at_5"], -r["points"]))


def timings(values):
    return {
        "median_ms": round(statistics.median(values), 3),
        "p95_ms": round(sorted(values)[math.ceil(0.95 * len(values)) - 1], 3),
    }


async def probe(http, model, name, cases):
    queries = []
    searches = []
    rows = []
    warm = model.encode([cases[0]["question"]], "query")[0]
    await search(http, warm, name=name)
    for case in cases:
        codes = None
        for _ in range(3):
            start = time.perf_counter_ns()
            vector = model.encode([case["question"]], "query")[0]
            middle = time.perf_counter_ns()
            hits = await search(http, vector, name=name)
            finish = time.perf_counter_ns()
            queries.append((middle - start) / 1e6)
            searches.append((finish - middle) / 1e6)
            observed = [hit["payload"]["code"] for hit in hits]
            if len(observed) != 5 or (codes is not None and observed != codes):
                raise RuntimeError("Incomplete or unstable top five")
            codes = observed
        rows.append(dict(id=case["id"], codes=codes, **metrics(case["expected"], codes)))
    return {
        "cases": rows,
        "recall_at_5": statistics.mean(r["recall"] for r in rows),
        "mrr_at_5": statistics.mean(r["rr"] for r in rows),
        "encode": timings(queries),
        "search": timings(searches),
    }


async def benchmark(http, model, docs):
    cases = json.loads((DATA / "retrieval_eval.json").read_text(encoding="utf-8"))
    codes = {doc["code"] for doc in docs}
    if (
        len(cases) != 10
        or len({c["id"] for c in cases}) != 10
        or not all(
            c["question"].strip() and c["expected"] and set(c["expected"]) <= codes for c in cases
        )
    ):
        raise ValueError("Invalid development set")
    result = {
        "documents": len(docs),
        "sections": sum(len(d["sections"]) for d in docs),
        "corpus_sha256": digest(docs),
        "questions_sha256": digest(cases),
        "model": MODEL,
        "revision": REVISION,
        "dimensions": DIM,
        "python": platform.python_version(),
        "architecture": platform.machine(),
        "qdrant": (await http.get("/")).json()["version"],
        "overlap_chars": OVERLAP,
        "max_batch": BATCH,
        "repetitions": 3,
        "experiments": [],
    }
    for size in SIZES:
        name, count = await ingest(http, model, docs, size)
        info = await api(http, "GET", f"/collections/{name}")
        config = info["config"]
        vectors = config["params"]["vectors"]
        if (
            vectors["distance"] != "Cosine"
            or vectors["size"] != DIM
            or config["hnsw_config"]["m"] != 16
        ):
            raise RuntimeError("Unexpected vector configuration")
        run = await probe(http, model, name, cases)
        result["experiments"].append(dict(size=size, collection=name, points=count, **run))
    choice = winner(result["experiments"])
    name, count = await ingest(http, model, docs, choice["size"])
    if (name, count) != (choice["collection"], choice["points"]):
        raise RuntimeError("Second import differs")
    vector = await asyncio.to_thread(model.encode, [cases[0]["question"]], "query")
    filtered = await search(http, vector[0], name=name, category="destination")
    scores = [p["score"] for p in filtered]
    if (
        len(scores) != 5
        or scores != sorted(scores, reverse=True)
        or any(p["payload"]["category"] != "destination" for p in filtered)
    ):
        raise RuntimeError("Filtered search failed")
    await publish(http, name)
    via_alias = await search(http, vector[0], category="destination")
    if [p["id"] for p in via_alias] != [p["id"] for p in filtered]:
        raise RuntimeError("Published collection differs")
    result.update(
        selected=choice["size"],
        reindexed=count,
        filtered_codes=[p["payload"]["code"] for p in filtered],
    )
    (CACHE / "benchmark.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("M2_RESULT=" + json.dumps(result, separators=(",", ":")), flush=True)
    return result
