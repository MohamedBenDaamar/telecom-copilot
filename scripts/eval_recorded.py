"""Reconcile model-assisted review labels with immutable receipts and source passages."""

import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

from app.generation import complete_context
from app.retrieval.corpus import digest
from app.retrieval.index import passages
from scripts.m4_section_compare import read_mode
from scripts.verify_starters import check_runs

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "docs/benchmarks"
REVIEW = ROOT / "docs/review/M4-diagnostic.csv"
MODES = "ABCS"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def labels(path):
    result = {}
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            if row["avis"] not in ("complet", "partiel", "corriger") or not row["motif"].strip():
                raise ValueError("Review requires a label and rationale")
            for mode in row["modes"]:
                key = (mode, row["cas"])
                if key in result or mode not in MODES:
                    raise ValueError(f"Invalid review {key}")
                result[key] = row["avis"]
    return result


def verify_citations(citations, chunks, sections):
    for c in citations:
        source = complete_context(chunks[c["passage_id"]], sections)["payload"]
        if any(source[key] != c[key] for key in ("source", "code", "section", "content", "title")):
            raise ValueError(f"Source mismatch: {c['passage_id']}")
    return len(citations)


def evaluate():
    cases = read(ROOT / "data/benchmark_candidates.json")
    snapshot = read(ROOT / "deployment/twilio.json")
    docs = snapshot["documents"]
    assert digest(docs) == snapshot["digest"]
    chunks = {c["id"]: c for c in passages(docs, 256)}
    sections = {(d["source"], s["section"]): s["content"] for d in docs for s in d["sections"]}
    notes = labels(REVIEW)
    report = {
        "scope": "model-assisted technical review, no human validation or Ragas",
        "cases": digest(cases),
        "corpus": digest(docs),
        "historical": {},
    }
    for mode in MODES:
        path = BENCH / f"m4_confirm_{mode}.json"
        rows = read_mode(path, cases)
        verdicts = {}
        count = 0
        for case in cases:
            key = case["id"]
            row = rows[key]
            count += verify_citations(row["citations"], chunks, sections)
            if not case["answerable"]:
                verdict = (
                    "hors_perimetre_refuse"
                    if row["status"] == "abstained"
                    else "hors_perimetre_repondu"
                )
            elif row["status"] == "abstained":
                verdict = "abstention"
            else:
                verdict = notes.pop((mode, key))
            verdicts[key] = verdict
        report["historical"][mode] = {
            "digest": digest(read(path)),
            "counts": dict(Counter(verdicts.values())),
            "citations": count,
            "verdicts": verdicts,
        }
    if notes:
        raise ValueError(f"Unexpected labels: {list(notes)}")
    runs = [read(BENCH / f"m6-starters/starter-run{n}.json") for n in (3, 4, 5)]
    prompts = [r["question"] for r in read(BENCH / "m6-starters-retrieval.json")["after"]]
    count = check_runs(runs, prompts, snapshot)
    for group in zip(*runs, strict=True):
        assert len({r["result"]["answer"] for r in group}) == 1
    rows = [r for run in runs for r in run]
    report["m6"] = {
        "runs": len(runs),
        "turns": len(rows),
        "citations": count,
        "digests": [digest(run) for run in runs],
        "median_ms": round(median(r["browser_ms"]["total"] for r in rows), 1),
        "under_800_ms": sum(r["browser_ms"]["total"] < 800 for r in rows),
    }
    prod = read(BENCH / "m8/receipt.json")
    turn = prod["comparison"]
    assert prod["posts"][0]["prompt"] == prompts[0]
    assert turn["result"]["answer"] == runs[0][0]["result"]["answer"]
    report["m8"] = {
        "digest": digest(prod),
        "browser_ms": turn["times"],
        "citations": verify_citations(turn["result"]["citations"], chunks, sections),
        "outside": prod["outside"]["status"],
    }
    retrieval = read(BENCH / "m4-chat-retrieval.json")
    assert retrieval["source"] == digest(docs) and retrieval["candidates"] == digest(cases)
    assert [r["id"] for r in retrieval["rows"]] == [c["id"] for c in cases]
    eligible = [r for r in retrieval["rows"] if r["answerable"]]
    report["offline"] = {
        stage: {
            "all_codes": sum(not r[stage]["missing_codes"] for r in eligible),
            "exact": sum(r[stage]["exact"] for r in eligible),
            "all_excerpts": sum(r[stage]["exact"] == r["targets"] for r in eligible),
        }
        for stage in ("top5", "prompt")
    }
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, ensure_ascii=False))
