"""Offline controls of the independent assessment and the paired-comparison tool."""

import hashlib
import json
import re

import pytest

from docs.testing.compare_dialogue import compare, BASE


def test_review_covers_blind_turns_without_relabeling_abstentions():
    path = BASE / "v2-reviewed-blind.json"
    judgment = json.loads((BASE / "v2-blind-assessment.json").read_text())
    assert judgment["trace_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    for turn, decision in zip(
        json.loads(path.read_text())["traces"], judgment["rows"], strict=True
    ):
        assert turn["id"] == decision["id"]
        values = {"full", "partial", "none"} if turn["status"] == "answered" else {None}
        assert decision["support"] in values and decision["usefulness"] in values
        assert decision["evidence_sufficient"] in {"yes", "partial", "no"}
        assert decision["reason"]
        assert set(re.findall(r"\[(C\d+)\]", decision["reason"])) <= {
            e["citation_id"] for e in turn["evidence"]
        }


def test_pairing_identity_and_guard_against_changing_judge(tmp_path):
    trace = BASE / "v2-reviewed-blind.json"
    receipt = BASE / "v2-reviewed-ragas.json"
    control = compare(trace, receipt)
    assert control["answered"] == [13, 13]
    assert all(row["difference"] == 0 for row in control["paired"].values())
    assert control["paired"]["context_precision"]["n"] == 26
    assert control["paired"]["faithfulness"]["n"] == 13
    altered = json.loads(receipt.read_text())
    altered["llm_model"] = "different"
    bad = tmp_path / "scores.json"
    bad.write_text(json.dumps(altered))
    with pytest.raises(ValueError, match="Non-comparable"):
        compare(trace, bad)
