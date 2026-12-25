"""Check three completed browser campaigns against the indexed Twilio snapshot."""

import json
from argparse import ArgumentParser
from pathlib import Path

from app.schemas.chat import Answer
from app.generation import complete_context
from app.retrieval.corpus import SNAPSHOT, digest, verify
from app.retrieval.index import passages


def check_runs(runs, questions, snapshot=None):
    ids, sessions = set(), set()
    count = 0
    if snapshot:
        documents = snapshot["documents"]
        verify(documents)
        chunks = {p["id"]: p for p in passages(documents, 256)}
        assert len(chunks) == 239
        sections = {
            (doc["source"], part["section"]): part["content"]
            for doc in documents
            for part in doc["sections"]
        }
    assert len(runs) == 3 and len(questions) == 4
    expected = ({"30003", "30007"}, {"30003"}, {"30007"}, {"30005", "30006"})
    for run in runs:
        assert len(run) == 4
        for i, row in enumerate(run):
            assert row["index"] == i and row["question"] == questions[i]
            assert row["posts"] == 1 and row["passed"] is True and "error" not in row
            assert row["request_id"] not in ids and row["session_id"] not in sessions
            ids.add(row["request_id"])
            sessions.add(row["session_id"])
            result = Answer.model_validate(row["result"])
            assert result.status == "answered" and result.retrieved == 5
            assert {item.code for item in result.citations} == expected[i]
            assert len({item.passage_id for item in result.citations}) == len(result.citations)
            timing = row["server_ms"]
            assert 0 < row["browser_ms"]["first"] <= row["browser_ms"]["total"]
            assert 0 < timing["model_first_raw_token"] <= timing["generation"]
            assert timing["model_first_raw_token"] == result.raw_first_token_ms
            assert (
                0
                < timing["validation"]
                <= timing["validated"]
                <= timing["first_public_token"]
                <= timing["total"]
            )
            for c in result.citations:
                if snapshot:
                    payload = complete_context(chunks[str(c.passage_id)], sections)["payload"]
                    for key in ("title", "code", "source", "section", "content"):
                        assert getattr(c, key) == payload[key], (
                            row["request_id"],
                            c.citation_id,
                            key,
                        )
                count += 1
    return count


def main():
    parser = ArgumentParser()
    parser.add_argument("receipts", nargs=3, type=Path)
    args = parser.parse_args()
    offline = json.loads(Path("docs/benchmarks/m6-starters-retrieval.json").read_text())
    snapshot = json.loads(SNAPSHOT.read_text())
    assert offline["snapshot"] == snapshot["digest"] == digest(snapshot["documents"])
    runs = [json.loads(path.read_text()) for path in args.receipts]
    count = check_runs(runs, [row["question"] for row in offline["after"]], snapshot)
    print(f"12 distinct turns, {count} citations matched to the source snapshot")


if __name__ == "__main__":
    main()
