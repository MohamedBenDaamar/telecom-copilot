"""Run Ragas only against a completed, human-reviewed M4 evaluation set.

This command intentionally fails closed: candidate questions or traces cannot
be turned into published quality scores.  CI can use ``--check-inputs`` to
validate the shape without importing Ragas or making model/API calls.
"""

import argparse
import json
from pathlib import Path


def load_reviewed_golden(path: Path) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if len(cases) < 15:
        raise ValueError("Ragas requires at least 15 golden questions")
    for case in cases:
        if case.get("human_reviewed") is not True or not case.get("reviewed_on"):
            raise ValueError(f"Human review is incomplete for {case.get('id', '<unknown>')}")
        if not case.get("reference", "").strip() or not case.get("sources"):
            raise ValueError(f"Reference or sources missing for {case.get('id', '<unknown>')}")
    return cases


def load_traces(path: Path, cases: list[dict]) -> list[dict]:
    document = json.loads(path.read_text(encoding="utf-8"))
    traces = document.get("traces", document) if isinstance(document, dict) else document
    by_id = {trace.get("id"): trace for trace in traces}
    rows = []
    for case in cases:
        trace = by_id.get(case["id"])
        if not trace:
            raise ValueError(f"Missing grounded trace for {case['id']}")
        if trace.get("status") != "answered":
            raise ValueError(f"Cannot score abstention as a generated answer: {case['id']}")
        contexts = trace.get("contexts")
        if not isinstance(contexts, list) or not contexts:
            raise ValueError(f"Missing contexts for {case['id']}")
        rows.append(
            {
                "user_input": case["question"],
                "response": trace["answer"],
                "reference": case["reference"],
                "retrieved_contexts": contexts,
            }
        )
    return rows


def evaluate_file(golden: Path, traces: Path, output: Path):
    cases = load_reviewed_golden(golden)
    rows = load_traces(traces, cases)
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
    except ImportError as error:
        raise SystemExit(
            "Install requirements.m4.txt to run Ragas; input validation succeeded."
        ) from error
    result = evaluate(
        Dataset.from_list(rows),
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--golden", type=Path, required=True)
        parser.add_argument("--traces", type=Path, required=True)
        parser.add_argument("--output", type=Path, required=True)
        parser.add_argument("--check-inputs", action="store_true")
        arguments = parser.parse_args()
        golden_cases = load_reviewed_golden(arguments.golden)
        trace_rows = load_traces(arguments.traces, golden_cases)
        if arguments.check_inputs:
            print(f"Ragas inputs valid: {len(trace_rows)} human-reviewed cases")
        else:
            evaluate_file(arguments.golden, arguments.traces, arguments.output)
            print(f"Ragas result written to {arguments.output}")
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from error
