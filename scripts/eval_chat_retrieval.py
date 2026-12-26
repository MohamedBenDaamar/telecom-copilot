"""Evaluate the production evidence selector against the frozen corpus, offline on CPU."""

import asyncio
import json
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from scripts.legacy_chat import focused_evidence
from app.schemas.chat import ChatRequest
from app.generation import Evidence, complete_context
from scripts.m4_legacy import relevant
from app.retrieval import hybrid, encoder
from app.retrieval.corpus import digest, verify
from app.retrieval.index import input_text, passages
from scripts.chat_worker import retrieve
from scripts.m4_section_compare import support_ranks

ROOT = Path(__file__).resolve().parents[1]


async def replay(snapshot, questions):
    import numpy as np

    docs = snapshot["documents"]
    verify(docs)
    if digest(docs) != snapshot["digest"]:
        raise ValueError("Invalid snapshot")
    for file in ("tokenizer.json", "onnx/model_quantized.onnx"):
        if not (encoder.CACHE / encoder.REVISION / file).is_file():
            raise FileNotFoundError(f"Prepare the E5 cache before offline evaluation: {file}")
    chunks = passages(docs, 256)
    sections = {(d["source"], s["section"]): s["content"] for d in docs for s in d["sections"]}
    model = encoder.Encoder()
    matrix = np.asarray(model.encode([input_text(c) for c in chunks], "passage"))
    lexical = hybrid.BM25(chunks)

    async def cosine(http, vector, *, name, category, code, limit):
        # E5 outputs unit vectors. Replace only the vector store, retaining both filters.
        scores = matrix @ vector
        return [
            dict(chunks[i], score=float(scores[i]))
            for i in np.argsort(-scores, kind="stable")
            if (not code or chunks[i]["payload"]["code"] == code)
            and (not category or chunks[i]["payload"]["category"] == category)
        ][:limit]

    predictions = {}
    with patch.object(hybrid, "search", cosine):
        for key, question in questions:
            chat = ChatRequest(prompt=question)
            vector = model.encode([question], "query")[0]
            hits = await retrieve(chat, None, vector, lexical)
            items = [
                Evidence.from_hit(complete_context(h, sections), n)
                for n, h in enumerate(hits[: chat.top_k], 1)
            ]
            subset = focused_evidence(question, items) if relevant(question, items) else []
            predictions[key] = (items, subset)
    return predictions


def measure(cases, predictions):
    rows = []
    for case in cases:
        items, subset = predictions[case["id"]]
        row = {
            "id": case["id"],
            "answerable": case["answerable"],
            "targets": len(case["supporting_passages"]),
            "eligible": bool(subset),
        }
        for stage, evidence in (("top5", items), ("prompt", subset)):
            ranks = support_ranks(case, {"evidence": [asdict(e) for e in evidence]})
            row[stage] = {
                "passages": [e.passage_id for e in evidence],
                "exact": sum(p["exact"] is not None for p in ranks),
                "codes": sorted({e.code for e in evidence}),
                "missing_codes": sorted(set(case["expected_codes"]) - {e.code for e in evidence}),
            }
        rows.append(row)
    return rows


def main():
    snapshot = json.loads((ROOT / "deployment/twilio.json").read_text())
    cases = json.loads((ROOT / "data/benchmark_candidates.json").read_text())
    predictions = asyncio.run(replay(snapshot, [(c["id"], c["question"]) for c in cases]))
    print(
        json.dumps(
            {
                "source": snapshot["digest"],
                "candidates": digest(cases),
                "encoder": encoder.REVISION,
                "method": "exact cosine + BM25, CPU, no generation",
                "rows": measure(cases, predictions),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
