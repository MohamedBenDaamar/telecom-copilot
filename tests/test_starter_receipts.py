"""Cross-check browser measurements with the independent offline retrieval receipt."""

import json
from pathlib import Path

import pytest

from scripts.verify_starters import check_runs

BENCHMARKS = Path(__file__).resolve().parents[1] / "docs/benchmarks"
DIRECTORY = BENCHMARKS / "m6-starters"


def load_campaign():
    runs = [json.loads((DIRECTORY / f"starter-run{n}.json").read_text()) for n in (3, 4, 5)]
    reference = json.loads((BENCHMARKS / "m6-starters-retrieval.json").read_text())["after"]
    return runs, reference


def test_browser_citations_match_independent_passage_ranks():
    runs, reference = load_campaign()
    assert check_runs(runs, [r["question"] for r in reference]) == 33
    live = {r["request_id"]: r for r in json.loads((DIRECTORY / "ranks.json").read_text())}
    assert len(live) == 12
    for run in runs:
        for result, offline in zip(run, reference, strict=True):
            for citation in result["result"]["citations"]:
                rank = int(citation["citation_id"][1:])
                passage = offline["passages"][rank - 1]
                observed = live[result["request_id"]]
                assert len(observed["passages"]) == 5
                assert citation["citation_id"] in observed["proposal_markers"]
                selected = observed["passages"][rank - 1]
                assert selected["passage_id"] == citation["passage_id"]
                assert selected["citation_id"] == citation["citation_id"]
                assert citation["score"] == pytest.approx(selected["score"] / (2 / 61))
                assert passage["offset"] == 0
                for key in ("code", "section", "passage_id"):
                    assert citation[key] == passage[key]


@pytest.mark.parametrize(
    "fault", ["reused", "unanswered", "wrong_question", "duplicate_post", "negative_time"]
)
def test_invalid_runs_are_rejected(fault):
    runs, reference = load_campaign()
    row = runs[-1][0]
    if fault == "reused":
        row["request_id"] = runs[0][0]["request_id"]
    elif fault == "unanswered":
        row["result"] = json.loads((DIRECTORY / "starter-live.json").read_text())[-1]["result"]
    elif fault == "wrong_question":
        row["question"] = reference[1]["question"]
    elif fault == "duplicate_post":
        row["posts"] = 2
    elif fault == "negative_time":
        row["browser_ms"]["first"] = -1
    with pytest.raises(AssertionError):
        check_runs(runs, [r["question"] for r in reference])
