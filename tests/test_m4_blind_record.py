import json
from pathlib import Path

from scripts.ragas_eval import fingerprint, load_traces


ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "docs/benchmarks"


def test_removing_all_targets_preserves_predictions():
    cases = json.loads((ROOT / "data/benchmark_candidates.json").read_text())
    candidate_path = RECEIPTS / "m4_checked_extractive.json"
    full = json.loads(candidate_path.read_text())
    blind = json.loads((RECEIPTS / "m4_checked_questions_only.json").read_text())
    assert full["points"] == blind["points"] == 239
    assert full["reranker"] is blind["reranker"] is None
    questions_only = [{k: row[k] for k in ("id", "question")} for row in blind["traces"]]
    assert blind["questions_sha256"] == fingerprint(questions_only)
    assert full["questions_sha256"] == fingerprint(cases)
    for left, right in zip(full["traces"], blind["traces"][:-1], strict=True):
        assert {k: v for k, v in left.items() if k != "timing_ms"} == {
            k: v for k, v in right.items() if k != "timing_ms"
        }
    rows, outcomes = load_traces(candidate_path, cases)
    assert len(rows) == 24
    assert set(outcomes["missed"]) == {"SMS-11", "SMS-14", "SMS-26"}
    assert len(outcomes["correct_abstention"]) == 3
    assert not outcomes["false_answer"]
    for row in blind["traces"]:
        assert len(row["contexts"]) == 5
    assert blind["traces"][-1]["abstention_reason"] == "insufficient_relevance"


def test_review_packet_uses_independent_reference_and_every_source():
    cases = json.loads((ROOT / "data/benchmark_candidates.json").read_text())
    packet = (ROOT / "docs/review/M4-golden-review.md").read_text()
    for case in cases:
        (row,) = [line for line in packet.splitlines() if line.startswith(f"| {case['id']} |")]
        assert case["reference"] in row
        assert case["review_decision"] == "PENDING_HUMAN_REVIEW"
        assert case["review_decision"] in row
        for url in case["sources"]:
            assert url in row
            assert "## Annexe " + url.split("/")[-1] in packet
        assert ("Hors périmètre" in row) == (not case["answerable"])


def test_generation_from_alternate_dataset_never_exposes_annotations(tmp_path):
    import asyncio
    from unittest.mock import AsyncMock, patch
    from scripts.m4_grounded_eval import run

    cases = [
        {
            "id": "case",
            "question": "Que signifie 30003 ?",
            "answerable": False,
            "reference": "sentinel",
            "expected_codes": ["99999"],
        }
    ]
    path = tmp_path / "alternative.json"
    path.write_text(json.dumps(cases))
    with patch("scripts.m4_grounded_eval.predict", new_callable=AsyncMock) as predict:
        predict.return_value = {"traces": []}
        receipt = asyncio.run(run(tmp_path / "receipt.json", dataset=path))
        assert predict.await_args.args[0] == [("case", "Que signifie 30003 ?")]
        assert not any("sentinel" in str(arg) for arg in predict.await_args.args)
    assert receipt["questions_sha256"] == fingerprint(cases)
