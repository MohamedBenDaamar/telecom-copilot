"""Check the SMS source catalogue independently of the retrieval pipeline."""

import csv
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
CATEGORIES = {"destination", "filtrage", "expediteur", "capacite", "compte", "message"}


def validate(rows, questions):
    urls = set()
    counts = Counter()
    for row in rows:
        code = row["code"]
        url = row["url"]
        if not code.isdecimal() or url != f"https://www.twilio.com/docs/api/errors/{code}":
            raise ValueError(f"Invalid error reference: {code}")
        if url in urls:
            raise ValueError(f"Duplicate URL: {url}")
        urls.add(url)
        counts[row["category"]] += 1
    if set(counts) != CATEGORIES or len(urls) < 30:
        raise ValueError("Incomplete source coverage")
    used = {url for question in questions for url in question["sources"]}
    if used - urls:
        raise ValueError("Benchmark refers to missing sources")
    return counts, len(used)


if __name__ == "__main__":
    cases = json.loads((DATA / "benchmark_candidates.json").read_text(encoding="utf-8"))
    with (DATA / "sources.csv").open(encoding="utf-8", newline="") as source:
        categories, referenced = validate(csv.DictReader(source), cases)
    print(dict(categories))
    print(f"{sum(categories.values())} unique sources, {referenced} in benchmark")
