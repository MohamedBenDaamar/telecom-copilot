"""Measure the effect of one evidence-bound retry on selected frozen B inputs."""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.m4_legacy import GroundedAnswerGenerator, NativeInstruct
from app.retrieval.corpus import DATA
from scripts.m4_grounded_eval import answer_trace
from scripts.m4_hosted_compare import load_frozen


def compare(source, dataset, ids, output):
    inputs, receipt_hash, _ = load_frozen(source, json.loads(dataset.read_text()))
    selected = [row for row in inputs if row[0] in ids]
    if not ids or len(selected) != len(ids) or output.exists():
        raise ValueError("Select unique IDs from B and a fresh output file")
    model = NativeInstruct()
    validator = GroundedAnswerGenerator(model)
    rows = []
    for repetition in range(1, 4):
        for identifier, question, evidence in selected:
            order = (False, True) if repetition % 2 else (True, False)
            for repair in order:
                start = time.perf_counter_ns()
                row = answer_trace(identifier, question, evidence, model, validator, repair=repair)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                rows.append(
                    {
                        "id": identifier,
                        "repetition": repetition,
                        "retry_enabled": repair,
                        "attempts": row["attempts"],
                        "status": row["status"],
                        "answer": row["answer"],
                        "reason": row["abstention_reason"],
                        "frozen_input_to_decision_ms": round(elapsed, 3),
                        **row["timing_ms"],
                    }
                )
    with output.open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "source_receipt_sha256": receipt_hash,
                "model": model.model_name,
                "revision": model.revision,
                "trials": rows,
            },
            stream,
            indent=2,
            ensure_ascii=False,
        )
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-b", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, default=DATA / "benchmark_candidates.json")
    parser.add_argument("--ids", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    compare(options.from_b, options.dataset, options.ids, options.output)
