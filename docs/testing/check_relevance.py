"""Sensitivity control for the installed Ragas formula. No language model requests."""

import json
import os
from importlib.metadata import version

os.environ["RAGAS_DO_NOT_TRACK"] = "true"
from ragas.metrics._answer_relevance import ResponseRelevanceOutput, ResponseRelevancy
from scripts.ragas_eval import build_local_models


def run():
    if version("ragas") != "0.2.15":
        raise RuntimeError("Expected Ragas 0.2.15")
    _, embeddings, _, name = build_local_models()
    metric = ResponseRelevancy(embeddings=embeddings)
    question = "Quel est le statut du message ?"
    inputs = [
        question,
        "Dans quel état se trouve le message ?",
        "Où en est la livraison de ce message ?",
    ]
    experiments = []
    for flags in ([0, 0, 0], [0, 1, 0]):
        outputs = [
            ResponseRelevanceOutput(question=q, noncommittal=flag)
            for q, flag in zip(inputs, flags, strict=True)
        ]
        value = metric._calculate_score(outputs, {"user_input": question})
        experiments.append({"noncommittal": flags, "score": float(value)})
    if experiments[0]["score"] <= 0 or experiments[1]["score"] != 0:
        raise ValueError("Unexpected relevance aggregation")
    return {
        "purpose": "Synthetic sensitivity control only. The original judge flags were not logged.",
        "ragas": version("ragas"),
        "embeddings": name,
        "strictness": metric.strictness,
        "input": question,
        "synthetic_questions": inputs,
        "controls": experiments,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, allow_nan=False))
