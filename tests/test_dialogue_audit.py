"""Offline controls of the independent assessment and the paired-comparison tool."""

import hashlib
import json
import re

import pytest

from docs.testing.compare_dialogue import compare, BASE


@pytest.mark.parametrize("source,review", [("v2-reviewed", "v2-blind"), ("claims", "claims")])
def test_review_covers_blind_turns_without_relabeling_abstentions(source, review):
    path = BASE / f"{source}-blind.json"
    judgment = json.loads((BASE / f"{review}-assessment.json").read_text())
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


def test_live_pairing_and_changed_contexts():
    after = BASE / "claims-blind.json"
    paired = compare(after, BASE / "claims-ragas.json")
    assert paired == json.loads((BASE / "claims-paired.json").read_text())
    assert paired["lost"] == ["SMS-09"]
    assert paired["recovered"] == ["SMS-02", "SMS-03", "SMS-08", "SMS-12", "SMS-22"]
    before = json.loads((BASE / "v2-reviewed-blind.json").read_text())["traces"]
    revised = json.loads(after.read_text())["traces"]
    assert paired["paired"]["faithfulness"]["n"] == 12
    assert paired["paired"]["context_precision"]["n"] == 26
    unchanged = []
    for left, right in zip(before, revised, strict=True):
        assert (left["id"], left["question"]) == (right["id"], right["question"])
        if left["status"] == right["status"] == "answered":

            def claims(turn):
                by_id = {c["citation_id"]: c["passage_id"] for c in turn["citations"]}
                return re.sub(r"\[(C\d+)\]", lambda m: by_id[m[1]], turn["answer"])

            if claims(left) == claims(right):
                unchanged.append(left["id"])
    assert len(unchanged) == 11 and "SMS-10" in unchanged
