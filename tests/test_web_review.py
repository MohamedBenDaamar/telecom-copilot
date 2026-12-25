import json
from collections import Counter

import pytest

from scripts.build_web_review import OUTPUT, REVIEW, ROOT, read, render
from scripts.ragas_eval import load_reviewed_golden


def test_review_is_reproducible_and_matches_archived_passages():
    assert OUTPUT.read_text(encoding="utf-8") == render()
    documents = read(ROOT / "deployment/twilio.json")["documents"]
    sections = {
        (doc["code"], doc["source"], section["section"]): section["content"]
        for doc in documents
        for section in doc["sections"]
    }
    cases = read(ROOT / "data/benchmark_candidates.json")
    assert len({case["id"] for case in cases}) == 30
    sources = set()
    count = 0
    for case in cases:
        for passage in case["supporting_passages"]:
            source = next(url for url in case["sources"] if url.endswith("/" + passage["code"]))
            key = (passage["code"], source, passage["section"])
            assert passage["content"] in sections[key]
            sources.add(source)
            count += 1
    assert (len(sources), count) == (16, 51)


def test_documentary_decisions_keep_controls_and_cannot_unlock_ragas(tmp_path):
    rows = read(REVIEW / "M4-revue-web.json")["cases"]
    business = [row for row in rows if row["answerable"]]
    assert len({row["category"] for row in business if row["decision"] == "ACCEPTED"}) == 6
    assert Counter(row["decision"] for row in business) == {"ACCEPTED": 24, "REVISE": 3}
    assert {row["id"] for row in rows if row["decision"] == "REVISE"} == {
        "SMS-06",
        "SMS-13",
        "SMS-15",
    }
    controls = [row for row in rows if not row["answerable"]]
    assert len(controls) == 3
    for row in controls:
        assert not row["sources"] and row["decision"] == "ACCEPTED"
    assert all(row["human_reviewed"] is False and row["reviewed_on"] is None for row in rows)
    target = tmp_path / "documentary.json"
    target.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="Human review is incomplete"):
        load_reviewed_golden(target)
