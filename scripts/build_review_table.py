"""Build a French human-review table from candidates and a grounded receipt."""

import argparse
import json
from pathlib import Path


def cell(value) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()


def build(candidates: Path, traces: Path, output: Path):
    cases = json.loads(candidates.read_text(encoding="utf-8"))
    document = json.loads(traces.read_text(encoding="utf-8"))
    by_id = {trace["id"]: trace for trace in document["traces"]}
    lines = [
        "# Relecture humaine M4 — questions candidates",
        "",
        "Décision attendue pour chaque ligne : `ACCEPTED`, `REJECTED` ou `REVISE`. "
        "Aucune ligne n’est validée dans ce fichier généré.",
        "",
        "| ID | Question | Réponse proposée | Passage exact fourni | URL Twilio | Décision |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for case in cases:
        trace = by_id[case["id"]]
        citations = trace.get("citations", [])
        citation = citations[0] if citations else {}
        answer = trace["answer"] if trace["status"] == "answered" else case["reference"]
        lines.append(
            "| "
            + " | ".join(
                [
                    cell(case["id"]),
                    cell(case["question"]),
                    cell(answer),
                    cell(citation.get("content", "Aucune preuve citée — abstention attendue.")),
                    cell(citation.get("source", "Aucune — hors périmètre")),
                    "PENDING_HUMAN_REVIEW",
                ]
            )
            + " |"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, default=Path("data/benchmark_candidates.json"))
    parser.add_argument("--traces", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("docs/review/M4-golden-review.md"))
    arguments = parser.parse_args()
    build(arguments.candidates, arguments.traces, arguments.output)
