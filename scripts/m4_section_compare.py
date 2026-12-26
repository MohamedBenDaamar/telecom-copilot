"""Replay the frozen RRF candidates and compare the audited blind receipts after inference."""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.benchmark import metrics
from app.retrieval.corpus import DATA
from scripts.legacy_ranking import section_rank
from scripts.m4_grounded_eval import evidence_hash
from scripts.ragas_eval import load_traces

DOCS = DATA.parent / "docs"
BENCHMARKS = DOCS / "benchmarks"


def read_mode(path, cases):
    load_traces(path, cases)
    doc = json.loads(path.read_text())
    traces = doc["traces"]
    if doc["evidence_sha256"] != evidence_hash(traces):
        raise ValueError(f"Stale evidence in {path}")
    return {row["id"]: row for row in traces}


def support_ranks(case, row):
    """Match whole audited excerpts within a single sentence-aligned passage."""
    ranks = []
    for proof in case["supporting_passages"]:
        valid = [
            (rank, hit)
            for rank, hit in enumerate(row["evidence"], 1)
            if hit["code"] == proof["code"] and hit["section"] == proof["section"]
        ]
        exact = next((rank for rank, hit in valid if proof["content"] in hit["content"]), None)
        ranks.append(
            {
                "code": proof["code"],
                "name": proof["section"],
                "section": valid[0][0] if valid else None,
                "exact": exact,
            }
        )
    return ranks


def compare_rankings(baseline, section):
    pool = []
    for hit in section["rrf_candidates"]:
        score = sum(1 / (60 + hit[k]) for k in ("dense_rank", "bm25_rank") if hit[k] is not None)
        if score != hit["score"]:
            raise ValueError("RRF score mismatch")
        pool.append({"id": hit["id"], "payload": hit})
    trials = []
    for _ in range(3):
        start = time.perf_counter_ns()
        plain = pool[:5]
        middle = time.perf_counter_ns()
        ranked = section_rank(section["question"], pool)[:5]
        end = time.perf_counter_ns()
        for hits, row in ((plain, baseline), (ranked, section)):
            if [hit["id"] for hit in hits] != [e["passage_id"] for e in row["evidence"]]:
                raise ValueError(f"Unexpected retrieval difference for {row['id']}")
        trials.append({"B_ns": middle - start, "S_ns": end - middle})
    return trials


def compare():
    cases = json.loads((DATA / "benchmark_candidates.json").read_text())
    earlier = json.loads((DOCS / "review/M4-candidates-1be2886.json").read_text())
    previous = {c["id"]: c for c in earlier}
    if list(previous) != [case["id"] for case in cases]:
        raise ValueError("Candidate IDs or order changed across campaigns")
    old = {m: read_mode(BENCHMARKS / f"m4_campaign_final_{m}.json", earlier) for m in "ABC"}
    initial_sections = {m: read_mode(BENCHMARKS / f"m4_sections_{m}.json", cases) for m in "ABCS"}
    new = {m: read_mode(BENCHMARKS / f"m4_confirm_{m}.json", cases) for m in "ABCS"}
    exploratory = {m: read_mode(BENCHMARKS / f"m4_audit_{m}.json", cases) for m in "ABCS"}
    records = []
    for case in cases:
        key = case["id"]
        record = {
            "id": key,
            "question_changed": case["question"] != previous[key]["question"],
            "reference_changed": case["reference"] != previous[key]["reference"],
            "selection_trials": compare_rankings(new["B"][key], new["S"][key]),
            "modes": {},
        }
        for mode, rows in new.items():
            row = rows[key]
            original = new["B"][key] if mode == "S" else old[mode][key]
            values = {
                "from": "confirm_B" if mode == "S" else f"initial_{mode}",
                "section_trial_changes": [
                    field
                    for field in ("evidence", "answer", "citations", "abstention_reason")
                    if initial_sections[mode][key][field] != row[field]
                ],
                "exploratory_changes": [
                    field
                    for field in ("evidence", "answer", "citations", "abstention_reason")
                    if exploratory[mode][key][field] != row[field]
                ],
                "before": original["abstention_reason"] or "answered",
                "after": row["abstention_reason"] or "answered",
                "changes": [
                    field
                    for field in ("evidence", "answer", "citations", "abstention_reason")
                    if original[field] != row[field]
                ],
                "complete_delta_ms": round(
                    row["timing_ms"]["complete_response"]
                    - original["timing_ms"]["complete_response"],
                    3,
                ),
            }
            if case["answerable"]:
                values["support"] = support_ranks(case, row)
                values["codes"] = metrics(case["expected_codes"], row["retrieved_codes"])
            record["modes"][mode] = values
        records.append(record)
    return records


def summarize(records):
    for mode in "ABCS":
        all_rows = [r["modes"][mode] for r in records]
        rows = [r for r in all_rows if "support" in r]
        print(
            mode,
            "recall/MRR",
            *[round(statistics.mean(r["codes"][m] for r in rows), 3) for m in ("recall", "rr")],
        )
        for field in ("section", "exact"):
            ranks = []
            for row in rows:
                support = row["support"]
                if field == "section":
                    support = {(p["code"], p["name"]): p for p in support}.values()
                ranks.extend(p[field] for p in support)
            print(
                field,
                "n/top1/top5/all",
                len(ranks),
                ranks.count(1),
                sum(bool(v) for v in ranks),
                sum(all(p[field] for p in r["support"]) for r in rows),
            )
        print(
            "changes",
            {
                k: sum(k in r["changes"] for r in all_rows)
                for k in ("evidence", "answer", "citations", "abstention_reason")
            },
        )
        if mode in "BS":
            print(
                "selection median ns",
                statistics.median(t[mode + "_ns"] for r in records for t in r["selection_trials"]),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = compare()
    summarize(records)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(records, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
