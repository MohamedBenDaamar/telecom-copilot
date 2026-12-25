"""Validate planning links and benchmark structure without network access."""

import argparse
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/planning/Plan-TelecomCopilot.md"


def check_cases(path, release):
    cases = json.loads(path.read_text(encoding="utf-8"))
    if len(cases) < 15:
        raise ValueError("At least 15 cases required")
    for key in ("id", "question"):
        values = {case[key].strip().casefold() for case in cases}
        if "" in values or len(values) != len(cases):
            raise ValueError(f"Empty or duplicate {key}")
    reviewed = 0
    answerable = 0
    categories = set()
    for case in cases:
        sources = case["sources"]
        categories.add(case.get("category"))
        if case.get("scope") == "out_of_scope":
            if case.get("answerable") is not False or sources:
                raise ValueError(f"Out-of-scope case has evidence in {case['id']}")
        else:
            answerable += 1
            if case.get("answerable") is not True or not case["reference"].strip() or not sources:
                raise ValueError(f"Missing answerable reference or sources in {case['id']}")
        for source in sources:
            if not re.fullmatch(r"https://www\.twilio\.com/docs/api/errors/[0-9]+", source):
                raise ValueError(f"Invalid source in {case['id']}")
        expected = set(case.get("expected_codes", []))
        observed = {source.rsplit("/", 1)[-1] for source in sources}
        if expected != observed:
            raise ValueError(f"Expected codes and sources differ in {case['id']}")
        if case["human_reviewed"] is True:
            reviewed += 1
            if date.fromisoformat(case["reviewed_on"]) > date.today():
                raise ValueError("Future review date")
        elif case["human_reviewed"] is not False or case["reviewed_on"] is not None:
            raise ValueError("Inconsistent review status")
    if release and reviewed != len(cases):
        raise ValueError("Human review incomplete")
    if answerable < 15:
        raise ValueError("At least 15 answerable cases required")
    required_categories = {"destination", "filtrage", "expediteur", "capacite", "compte", "message"}
    if not required_categories <= categories:
        raise ValueError("Candidate set does not cover all six corpus categories")
    print(
        f"{len(cases)} questions, {answerable} answerable, {reviewed} reviewed, "
        f"{sum(len(c['sources']) > 1 for c in cases)} multi-source, "
        f"{len(cases) - answerable} out-of-scope"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--release", action="store_true")
    release = parser.parse_args().release
    for doc in [ROOT / "README.md", *ROOT.glob("docs/**/*.md")]:
        links = re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8"))
        for link in links:
            if link.startswith("#"):
                anchors = {
                    heading.lower().replace(" ", "-")
                    for heading in re.findall(r"^#+ (.+)$", doc.read_text(encoding="utf-8"), re.M)
                }
                if link[1:] not in anchors:
                    raise ValueError(f"Missing heading in {doc.name}: {link}")
                continue
            if "://" not in link and not (doc.parent / link).is_file():
                raise ValueError(f"Broken link in {doc.name}: {link}")
    rows = [
        line.strip("|").split("|")
        for line in PLAN.read_text().splitlines()
        if line.startswith("| M")
    ]
    ids, sessions, pending = set(), set(), []
    for row in rows:
        code, session, test, proof, chapter, state = [v.strip() for v in row]
        if code in ids or not re.fullmatch("M[0-9]-[0-9]{2}", code):
            raise ValueError(f"Invalid or duplicate criterion {code}")
        if not test or not proof or not re.fullmatch("[0-9]{2}", chapter):
            raise ValueError(f"Missing traceability for {code}")
        ids.add(code)
        sessions.add(session)
        if state == "VALIDÉ":
            if not (ROOT / proof).is_file():
                raise ValueError(f"Missing proof for {code}")
            if not list(ROOT.glob(f"docs/report/chapters/{chapter}-*.md")):
                raise ValueError(f"Missing chapter for {code}")
        elif state in {"OUVERT", "BLOQUÉ"}:
            pending.append(code)
        elif state != "OPTION" or code != "M8-03":
            raise ValueError(f"Invalid status for {code}")
    if sessions != {f"S{i}" for i in range(1, 8)}:
        raise ValueError("Incomplete session mapping")
    if {code[:2] for code in ids} != {f"M{i}" for i in range(10)}:
        raise ValueError("Incomplete milestone mapping")
    print(f"{len(ids)} criteria, {len(sessions)} sessions, {len(pending)} pending")
    print("Original candidates, before individual review")
    check_cases(ROOT / "data/benchmark_candidates.json", False)
    golden = ROOT / "data/benchmark_golden.json"
    if golden.is_file():
        print("Individually reviewed SMS references")
        check_cases(golden, True)
    elif release:
        raise ValueError("Missing human-reviewed benchmark")
    if release and pending:
        raise ValueError(f"Outstanding criteria: {', '.join(pending)}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from error
