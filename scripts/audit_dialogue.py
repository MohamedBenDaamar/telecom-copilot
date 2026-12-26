"""Replay the original M4 relevance gate on supplied, ideal evidence, without inference."""

import json
from pathlib import Path

from app.generation import ERROR_CODE, Evidence
from scripts.m4_legacy import GroundedAnswerGenerator, relevant
from scripts.m4_grounded_eval import answer_trace

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = [
    "whats ur name ?",
    "is there the code 444",
    "L'erreur 30000 que ssignifie ?",
    "quelle sont les erreur et leur difnision?",
    "Quelles sont les erreurs et leurs définitions ?",
    "Comment interpréter 30001 ?",
    "What does 30008 mean?",
    "Que signifie le code 30008 ?",
    "Que signifie le code 30003 et le code 444 ?",
    "Mon SMS est bloqué avec le code 444",
    "Et pour celui-là ?",
]


def audit():
    docs = json.loads((ROOT / "deployment/twilio.json").read_text())["documents"]
    sample = json.loads((ROOT / "data/raw/twilio_sample.json").read_text())
    evidence = {
        d["code"]: Evidence(
            "C1",
            d["doc_id"],
            d["code"],
            d["source"],
            d["title"],
            "Description",
            d["sections"][0]["content"],
        )
        for d in docs
    }

    def replay(question):
        codes = sorted(set(ERROR_CODE.findall(question)))
        # In the absence of a code, supply the filtering description as a positive control.
        passages = [evidence[c] for c in (codes or ["30007"]) if c in evidence]
        allowed = relevant(question, passages)
        reason = None
        if not allowed:
            trace = answer_trace("audit", question, passages, None, GroundedAnswerGenerator(None))
            assert not trace["attempts"]
            reason = trace["abstention_reason"]
        return {"prompt": question, "parsed": codes, "gate_open": allowed, "reason": reason}

    return {
        "scope": "M4 relevance gate only, supplied descriptions, no ranking or generation",
        "examples": len(sample),
        "documents": len(evidence),
        "cases": [replay(q) for q in PROMPTS],
        "accepted_by_pattern": {
            pattern: sum(replay(pattern.format(code))["gate_open"] for code in evidence)
            for pattern in (
                "{}",
                "Que signifie le code {} ?",
                "C'est quoi {} ?",
                "Explique {}",
                "Définition de {}",
                "What does {} mean?",
                "Comment interpréter {} ?",
            )
        },
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
