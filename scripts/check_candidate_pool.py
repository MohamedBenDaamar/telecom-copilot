"""Replay explicit identifiers before BGE with real E5 and BM25, substituting local cosine for Qdrant."""

import asyncio
import json
from unittest.mock import patch

from app.catalogue import snapshot, verified_passages
from app.retrieval import hybrid, encoder
from app.retrieval.index import input_text, passages
from app.schemas.chat import ChatRequest
from app.services.rag_engine import retrieve
from app.dialogue import numbers
from scripts.campaign_v2 import robustness


async def run():
    import numpy as np

    chunks = passages(snapshot(), 256)
    model = encoder.Encoder()
    matrix = np.asarray(model.encode([input_text(h) for h in chunks], "passage"))
    lexical = hybrid.BM25(chunks)

    async def cosine(http, vector, *, category, code, limit, name):
        scores = matrix @ vector
        return [
            dict(chunks[i], score=float(scores[i]))
            for i in np.argsort(-scores, kind="stable")
            if (not code or chunks[i]["payload"]["code"] == code)
            and (not category or chunks[i]["payload"]["category"] == category)
        ][:limit]

    cases = [
        s["turns"][0]
        for s in robustness()
        if s["group"] in ("comparison", "diagnosis", "history", "typos")
        and numbers(s["turns"][0])[0]
    ]
    cases.append("Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?")
    results = []
    with patch.object(hybrid, "search", cosine):
        for prompt, vec in zip(cases, model.encode(cases, "query"), strict=True):
            hits = (await retrieve(ChatRequest(prompt=prompt), None, vec, lexical))[:20]
            if not all(verified_passages()[h["id"]] == h["payload"] for h in hits):
                raise ValueError("Invalid source")
            results.append(
                dict(
                    prompt=prompt,
                    covered=set(numbers(prompt)[0]) == {h["payload"]["code"] for h in hits},
                    candidates=[h["id"] for h in hits],
                )
            )
    return dict(
        method="Explicit code retention before BGE, using filtered E5 cosine in memory plus BM25 and RRF. No generation or semantic grading.",
        chunks=len(chunks),
        cases=len(cases),
        covered=sum(r["covered"] for r in results),
        results=results,
    )


if __name__ == "__main__":
    verification = asyncio.run(run())
    print(json.dumps(verification, ensure_ascii=False, indent=2))
    if verification["cases"] != verification["covered"]:
        raise SystemExit(1)
