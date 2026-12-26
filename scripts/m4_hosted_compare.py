"""Configuration D. Replay the exact ordered evidence in a configuration B receipt."""

import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import Evidence
from scripts.m4_legacy import GroundedAnswerGenerator, NativeInstruct
from scripts.m4_hosted import OpenAIProposer, require_openai
from app.retrieval.corpus import DATA, digest
from scripts.m4_grounded_eval import RETRY_POLICY, answer_trace, evidence_hash


def load_frozen(path, cases):
    payload = path.read_bytes()
    doc = json.loads(payload)
    if (
        doc.get("configuration") != "B"
        or doc.get("retrieval") != "rrf"
        or doc.get("reranker") is not None
        or doc.get("generation_model") != NativeInstruct.qwen_4b
        or doc.get("evidence_status") != "blind_predictions"
    ):
        raise ValueError("A blind Qwen3-4B configuration B receipt is required")
    if doc.get("questions_sha256") != digest(cases):
        raise ValueError("Frozen receipt has a different dataset fingerprint")
    traces = doc["traces"]
    pairs = [(c["id"], c["question"]) for c in cases]
    if [(t["id"], t["question"]) for t in traces] != pairs or len({i for i, _ in pairs}) != len(
        pairs
    ):
        raise ValueError("Frozen questions or ordering differ")
    if evidence_hash(traces) != doc.get("evidence_sha256"):
        raise ValueError("Frozen evidence fingerprint mismatch")
    inputs = []
    for row in traces:
        evidence = [Evidence(**item) for item in row["evidence"]]
        if (
            len(evidence) != 5
            or len({e.passage_id for e in evidence}) != 5
            or [e.content for e in evidence] != row["contexts"]
            or [e.code for e in evidence] != row["retrieved_codes"]
            or any(
                e.citation_id != f"C{n}"
                or not re.fullmatch(r"3\d{4}", e.code)
                or not isinstance(e.score, (int, float))
                or not math.isfinite(e.score)
                or e.score <= 0
                or not e.content.strip()
                or e.source != f"https://www.twilio.com/docs/api/errors/{e.code}"
                for n, e in enumerate(evidence, 1)
            )
        ):
            raise ValueError("Invalid frozen passage or citation order")
        inputs.append((row["id"], row["question"], evidence))
    return inputs, hashlib.sha256(payload).hexdigest(), doc["evidence_sha256"]


def run(source, dataset, output, model, *, allow_openai=False, check_only=False):
    cases = json.loads(dataset.read_text())
    inputs, source_hash, evidence_digest = load_frozen(source, cases)
    if check_only:
        return {"questions": len(inputs), "evidence_sha256": evidence_digest}
    if output is None or output.exists():
        raise ValueError("A fresh output path is required")
    require_openai(allow_openai, model)
    validator = GroundedAnswerGenerator(NativeInstruct())
    proposer = OpenAIProposer(model, allow_openai=allow_openai)
    traces = []
    try:
        for identifier, question, evidence in inputs:
            start = time.perf_counter_ns()
            row = answer_trace(identifier, question, evidence, proposer, validator, repair=True)
            row["timing_ms"]["request_first_token"] = row["timing_ms"]["first_token"]
            row["timing_ms"]["complete_response"] = round((time.perf_counter_ns() - start) / 1e6, 3)
            traces.append(row)
    finally:
        proposer.client.close()
    if evidence_hash(traces) != evidence_digest:
        raise ValueError("Replay changed frozen evidence")
    doc = {
        "configuration": "D",
        "retrieval": "frozen_B",
        "evidence_status": "blind_predictions",
        "source_receipt_sha256": source_hash,
        "evidence_sha256": evidence_digest,
        "questions_sha256": digest(cases),
        "generation_model": model,
        "retry_policy": RETRY_POLICY,
        "validator": NativeInstruct.qwen_4b,
        "traces": traces,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(doc, stream, ensure_ascii=False, indent=2)
    return {"questions": len(traces), "output": str(output)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-b", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, default=DATA / "benchmark_candidates.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--allow-openai", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    print(
        run(
            args.from_b,
            args.dataset,
            args.output,
            args.model,
            allow_openai=args.allow_openai,
            check_only=args.check_only,
        )
    )
