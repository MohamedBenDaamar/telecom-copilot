"""Check passage selection against frozen annotations. No model inference or score substitution."""

import json
from pathlib import Path

from app.catalogue import verified_passages
from app.generation import Evidence
from app.retrieval.hybrid import preferred_sections
from app.services.rag_engine import focus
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
        kept, _ = focus(original, [], trace["route"]["codes"], topic)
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
