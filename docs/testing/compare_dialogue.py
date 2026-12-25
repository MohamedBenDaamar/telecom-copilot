"""Paired report of two frozen SMS campaigns. No model or network calls."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

from scripts.ragas_eval import load_reviewed_golden, load_traces, ANSWER_METRICS, CONTEXT_METRICS

BASE = Path("docs/benchmarks")


def verified(traces, receipt, cases):
    rows, outcomes = load_traces(traces, cases)
    result = json.loads(receipt.read_text())
    if result["trace_receipt_sha256"] != hashlib.sha256(traces.read_bytes()).hexdigest():
        raise ValueError("Score file does not match traces")
    if result["outcomes"] != outcomes or set(result["scores"]) != {c["id"] for c in cases}:
        raise ValueError("Different cohort")
    for case, row in zip(cases, rows, strict=True):
        expected = set(CONTEXT_METRICS if row["retrieved_contexts"] else ())
        if "response" in row:
            expected.update(ANSWER_METRICS)
        if set(result["scores"][case["id"]]) != expected:
            raise ValueError("Missing or unexpected score")
    return result


def compare(traces, receipt):
    cases = load_reviewed_golden(Path("data/benchmark_golden.json"))
    before = verified(BASE / "v2-reviewed-blind.json", BASE / "v2-reviewed-ragas.json", cases)
    after = verified(traces, receipt, cases)
    for key in ("ragas_version", "llm_model", "embedding_model", "inference"):
        if before[key] != after[key]:
            raise ValueError(f"Non-comparable judge: {key}")
    answered = [set(r["outcomes"]["answered"]) for r in (before, after)]
    result = {
        "questions": len(cases),
        "answered": [len(group) for group in answered],
        "recovered": sorted(answered[1] - answered[0]),
        "lost": sorted(answered[0] - answered[1]),
        "paired": {},
    }
    for metric in (*CONTEXT_METRICS, *ANSWER_METRICS):
        pairs = []
        for case in cases:
            left, right = [r["scores"][case["id"]].get(metric) for r in (before, after)]
            if left is not None and right is not None:
                if not math.isfinite(left) or not math.isfinite(right):
                    raise ValueError("Non-finite metric")
                pairs.append((left, right))
        result["paired"][metric] = dict(
            n=len(pairs),
            before=fmean(a for a, b in pairs) if pairs else None,
            after=fmean(b for a, b in pairs) if pairs else None,
            difference=fmean(b - a for a, b in pairs) if pairs else None,
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    print(
        json.dumps(compare(folder / "blind.json", folder / "ragas.json"), indent=2, allow_nan=False)
    )
