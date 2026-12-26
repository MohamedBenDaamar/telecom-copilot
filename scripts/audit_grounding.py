"""Check passage selection against frozen annotations. No model inference or score substitution."""

import json
from pathlib import Path

from app.catalogue import verified_passages
from app.generation import Evidence
from scripts.legacy_ranking import preferred_sections
from scripts.ragas_eval import load_reviewed_golden, load_traces


def stats(case, evidence):
    expected = case["supporting_passages"]

    def covers(e, s):
        return e.code == s["code"] and e.section == s["section"]

    return dict(
        passages=len(evidence),
        matching_sections=sum(any(covers(e, s) for s in expected) for e in evidence),
        exact=sum(
            any(covers(e, s) and s["content"] in e.content for e in evidence) for s in expected
        ),
        sections=sum(any(covers(e, s) for e in evidence) for s in expected),
    )


def _historical_selection(evidence, codes, topic):
    """Reproduce the archived claims-focus comparison outside the chat pipeline."""
    if not evidence:
        return evidence
    sections = {
        "meaning": ("Description",),
        "both": ("Description", "Possible solutions"),
        "check": ("Description", "Possible solutions"),
    }.get(topic, ())
    keep = set()
    if not codes or not sections or (topic == "check" and len(evidence) <= 3):
        return evidence
    if topic == "check" and len(codes) > 1:
        sections = ("Possible solutions",)
    for code in codes:
        group = [e for e in evidence if e.code == code]
        for section in sections:
            matches = [e for e in group if e.section == section]
            if not matches:
                continue
            # Follow the section generator's exact choice for definitions and comparisons.
            if len(codes) > 1 or topic == "meaning":
                keep.add(min(matches, key=lambda e: e.offset).passage_id)
            else:
                keep.update(e.passage_id for e in matches)
        if group and not any(e.passage_id in keep for e in group):
            keep.add(group[0].passage_id)
    return [e for e in evidence if e.passage_id in keep]


def audit():
    baseline = Path("docs/benchmarks/v2-reviewed-blind.json")
    cases = load_reviewed_golden(Path("data/benchmark_golden.json"))
    load_traces(baseline, cases)
    registry = verified_passages()
    results = []
    for case, trace in zip(cases, json.loads(baseline.read_text())["traces"], strict=True):
        if case["id"] != trace["id"]:
            raise ValueError("Trace ordering mismatch")
        original = [
            Evidence.from_hit(dict(id=item["passage_id"], payload=registry[item["passage_id"]]), i)
            for i, item in enumerate(trace["evidence"], 1)
        ]
        # The old trace retained the route but not the planner's topic. Use the same
        # deterministic section hints for the replay, never the expected codes.
        hints = preferred_sections(trace["question"])
        topic = {
            ("Description",): "meaning",
            ("Possible solutions",): "check",
            ("Possible solutions", "Description"): "both",
        }.get(hints, "specific")
        kept = _historical_selection(original, trace["route"]["codes"], topic)
        results.append(
            dict(
                id=trace["id"],
                hint=topic,
                original=stats(case, original),
                focused=stats(case, kept),
                passage_ids=[e.passage_id for e in kept],
            )
        )
    totals = {
        group: {key: sum(t[group][key] for t in results) for key in results[0][group]}
        for group in ("original", "focused")
    }
    return dict(
        method="Offline replay of frozen top-k with inferred topic. No Ragas or new generation.",
        totals=totals,
        rows=results,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
