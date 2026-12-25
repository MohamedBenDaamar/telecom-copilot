import json
from collections import Counter

import pytest

from scripts.eval_recorded import BENCH, ROOT, evaluate, labels
from scripts.eval_chat_retrieval import measure
from app.generation import Evidence


def test_review_covers_all_turns_and_no_candidate_is_marked_by_scoring():
    path = ROOT / "data/benchmark_candidates.json"
    before = path.read_bytes()
    result = evaluate()
    assert result == json.loads((BENCH / "m4-technical-review.json").read_text())
    assert path.read_bytes() == before
    counts = Counter()
    for row in result["historical"].values():
        assert len(row["verdicts"]) == 30
        assert row["counts"]["hors_perimetre_refuse"] == 3
        counts.update(row["counts"])
    assert sum(counts.values()) == 120
    assert counts["complet"] + counts["partiel"] + counts["corriger"] == 67
    assert result["m6"]["turns"] == 12 and result["m6"]["citations"] == 33
    assert result["m8"]["citations"] == 4


def test_reject_double_annotation(tmp_path):
    path = tmp_path / "duplicate.csv"
    path.write_text("cas;modes;avis;motif\n" + "SMS-01;A;partiel;Justification\n" * 2)
    with pytest.raises(ValueError, match="Invalid review"):
        labels(path)


def test_shorter_prompt_keeps_code_but_can_lose_evidence():
    key = "sample"
    proof = {"section": "Description", "code": "30001", "content": "First. Second."}
    cases = [
        {"id": key, "answerable": True, "expected_codes": ["30001"], "supporting_passages": [proof]}
    ]

    def sample(content):
        return Evidence("C1", "p", "30001", "src", "title", "Description", content)

    (row,) = measure(cases, {key: ([sample("First. Second.")], [sample("First.")])})
    assert row["top5"]["exact"] == 1
    assert row["prompt"]["exact"] == 0 and not row["prompt"]["missing_codes"]
