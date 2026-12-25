"""Build the French review packet from proposed references and the corpus snapshot."""

import argparse
import json
from pathlib import Path


def cell(value) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()


def build(candidates: Path, snapshot: Path, output: Path):
    cases = json.loads(candidates.read_text(encoding="utf-8"))
    documents = {doc["source"]: doc for doc in json.loads(snapshot.read_text())["documents"]}
    used = {}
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
        sources = [documents[url] for url in case["sources"]]
        used.update({doc["code"]: doc for doc in sources})
        citations = []
        proofs = case["supporting_passages"]
        if {item["code"] for item in proofs} != {doc["code"] for doc in sources}:
            raise ValueError(f"Incomplete evidence for {case['id']}")
        for item in proofs:
            code = item["code"]
            section = item["section"]
            if not item["content"] or not any(
                s["section"] == section and item["content"] in s["content"]
                for s in used[code]["sections"]
            ):
                raise ValueError(f"Passage absent from source for {case['id']}")
            citations.append(f"[{code} · {section}](#annexe-{code}) — {cell(item['content'])}")
        lines.append(
            "| "
            + " | ".join(
                [
                    cell(case["id"]),
                    cell(case["question"]),
                    cell(case["reference"]),
                    "<br>".join(citations) or "Hors périmètre",
                    "<br>".join(doc["source"] for doc in sources) or "—",
                    case["review_decision"],
                ]
            )
            + " |"
        )
    for code, doc in sorted(used.items()):
        lines.extend(["", f"## Annexe {code}", "", doc["title"], "", doc["source"]])
        for section in doc["sections"]:
            lines.extend(["", f"### {section['section']}", "", section["content"]])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, default=Path("data/benchmark_candidates.json"))
    parser.add_argument("--snapshot", type=Path, default=Path("data/cache/twilio.json"))
    parser.add_argument("--output", type=Path, default=Path("docs/review/M4-golden-review.md"))
    arguments = parser.parse_args()
    build(arguments.candidates, arguments.snapshot, arguments.output)
