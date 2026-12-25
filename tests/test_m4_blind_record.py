import json
from pathlib import Path

from scripts.ragas_eval import fingerprint, load_traces


ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "docs/benchmarks"


def test_removing_all_targets_preserves_predictions():
    cases = json.loads((ROOT / "docs/review/M4-candidates-1be2886.json").read_text())
    candidate_path = RECEIPTS / "m4_extractive_verified.json"
    full = json.loads(candidate_path.read_text())
    blind = json.loads((RECEIPTS / "m4_questions_only_verified.json").read_text())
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
    assert len(rows) == 27
    assert sum("response" in row for row in rows) == 23
    assert set(outcomes["missed"]) == {"SMS-11", "SMS-13", "SMS-14", "SMS-26"}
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
        assert not case["human_reviewed"] and case["reviewed_on"] is None
        assert {e["code"] for e in case["supporting_passages"]} == set(case["expected_codes"])
        for excerpt in case["supporting_passages"]:
            section = packet.split("## Annexe " + excerpt["code"] + "\n", 1)[1].split(
                "## Annexe ", 1
            )[0]
            content = section.split("### " + excerpt["section"] + "\n", 1)[1].split("### ", 1)[0]
            assert excerpt["content"] in row and excerpt["content"] in content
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


def test_extra_challenge_preserves_failure_and_retest():
    before = json.loads((RECEIPTS / "m4_extra_blind_docker.json").read_text())
    after = json.loads((RECEIPTS / "m4_extra_docker_retest.json").read_text())
    assert before["questions_sha256"] == after["questions_sha256"]
    for left, right in zip(before["traces"], after["traces"], strict=True):
        assert left["question"] == right["question"]
        assert left["evidence"] == right["evidence"]
        assert len(right["evidence"]) == 5
        if right["id"] == "X05":
            assert (left["status"], right["status"]) == ("abstained", "answered")
        else:
            assert left["status"] == right["status"]


def test_native_receipt_preserves_citations_and_comparison_failures():
    doc = json.loads((RECEIPTS / "m4_blind_verified.json").read_text())
    traces = {row["id"]: row for row in doc["traces"]}
    queries = [{k: t[k] for k in ("id", "question")} for t in doc["traces"]]
    assert doc["questions_sha256"] == fingerprint(queries)
    assert doc["points"] == 239 and doc["reranker"] is None
    assert len(traces) == 31
    assert sum(t["status"] == "answered" for t in traces.values()) == 15
    for row in traces.values():
        assert len(row["evidence"]) == 5
        for citation in row["citations"]:
            assert row["evidence"][int(citation["citation_id"][1:]) - 1] == citation
    assert traces["SMS-13"]["abstention_reason"] == "missing_initial_check"
    assert traces["SMS-11"]["abstention_reason"] == "unsupported_claim"
    assert {item["code"] for item in traces["SMS-14"]["citations"]} == {"30005", "30006"}
    assert all(
        traces[key]["abstention_reason"] == "insufficient_relevance"
        for key in ("SMS-28", "SMS-29", "SMS-30", "probe-sms")
    )
