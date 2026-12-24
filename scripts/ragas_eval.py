"""Run Ragas only against a completed, human-reviewed M4 evaluation set.

This command intentionally fails closed: candidate questions or traces cannot
be turned into published quality scores.  CI can use ``--check-inputs`` to
validate the shape without importing Ragas or making model/API calls.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CITATION = re.compile(r"\[C(?P<number>[1-9][0-9]*)\]")

URL = re.compile(r"https://www\.twilio\.com/docs/api/errors/(?P<code>[0-9]+)")


def fingerprint(value) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def load_reviewed_golden(path: Path) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if len(cases) < 15:
        raise ValueError("Ragas requires at least 15 golden questions")
    ids = [case.get("id") for case in cases]
    questions = [case.get("question", "").strip().casefold() for case in cases]
    if any(not value for value in ids + questions) or len(ids) != len(set(ids)):
        raise ValueError("Golden IDs must be non-empty and unique")
    if len(questions) != len(set(questions)):
        raise ValueError("Golden questions must be unique")
    if sum(case.get("answerable") is True for case in cases) < 15:
        raise ValueError("Ragas requires at least 15 answerable golden questions")
    for case in cases:
        if case.get("human_reviewed") is not True or not case.get("reviewed_on"):
            raise ValueError(f"Human review is incomplete for {case.get('id', '<unknown>')}")
        if case.get("answerable") is True:
            if not case.get("reference", "").strip() or not case.get("sources"):
                raise ValueError(f"Reference or sources missing for {case.get('id', '<unknown>')}")
        elif case.get("sources"):
            raise ValueError(f"Out-of-scope case has sources: {case.get('id', '<unknown>')}")
        if case.get("review_decision") != "ACCEPTED":
            raise ValueError(f"Review decision is not accepted for {case.get('id', '<unknown>')}")
        source_codes = {URL.fullmatch(source).group("code") for source in case.get("sources", [])}
        if source_codes != set(case.get("expected_codes", [])):
            raise ValueError(f"Golden sources do not match expected codes: {case['id']}")
    return cases


def load_traces(path: Path, cases: list[dict]) -> list[dict]:
    document = json.loads(path.read_text(encoding="utf-8"))
    traces = document.get("traces", document) if isinstance(document, dict) else document
    if isinstance(document, dict) and document.get("questions_sha256") != fingerprint(cases):
        raise ValueError("Trace receipt is stale for this golden question set")
    if not isinstance(traces, list) or len(traces) != len(cases):
        raise ValueError("Trace count does not match the golden question count")
    trace_ids = [trace.get("id") for trace in traces]
    if len(trace_ids) != len(set(trace_ids)):
        raise ValueError("Trace IDs must be unique")
    by_id = {trace.get("id"): trace for trace in traces}
    case_ids = {case["id"] for case in cases}
    if set(by_id) != case_ids:
        raise ValueError("Trace IDs do not match golden IDs")
    rows = []
    for case in cases:
        trace = by_id.get(case["id"])
        if not trace:
            raise ValueError(f"Missing grounded trace for {case['id']}")
        if trace.get("question") != case["question"]:
            raise ValueError(f"Trace question mismatch for {case['id']}")
        if trace.get("expected_codes", []) != case.get("expected_codes", []):
            raise ValueError(f"Trace expected codes mismatch for {case['id']}")
        if trace.get("status") != "answered":
            raise ValueError(f"Cannot score abstention as a generated answer: {case['id']}")
        contexts = trace.get("contexts")
        if not isinstance(contexts, list) or not contexts:
            raise ValueError(f"Missing contexts for {case['id']}")
        citations = trace.get("citations")
        if not isinstance(citations, list) or not citations:
            raise ValueError(f"Missing citations for {case['id']}")
        citation_ids = [citation.get("citation_id") for citation in citations]
        answer_ids = [f"C{match.group('number')}" for match in CITATION.finditer(trace["answer"])]
        if set(citation_ids) != set(answer_ids) or len(citation_ids) != len(set(citation_ids)):
            raise ValueError(f"Citation markers do not match trace metadata for {case['id']}")
        for citation in citations:
            source_match = URL.fullmatch(citation.get("source", ""))
            if not source_match or citation.get("code") != source_match.group("code"):
                raise ValueError(f"Invalid citation source mapping for {case['id']}")
            if citation["source"] not in case.get("sources", []):
                raise ValueError(f"Citation is outside the reviewed sources for {case['id']}")
            if citation.get("content") not in contexts:
                raise ValueError(f"Citation passage is absent from contexts for {case['id']}")
        rows.append(
            {
                "user_input": case["question"],
                "response": trace["answer"],
                "reference": case["reference"],
                "retrieved_contexts": contexts,
            }
        )
    return rows


def build_local_models():
    """Configure local-only Ragas models; never fall back to a paid provider."""
    llm_name = os.getenv("RAGAS_LLM_MODEL", "google/flan-t5-small")
    embedding_name = os.getenv(
        "RAGAS_EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    if os.getenv("RAGAS_EXTERNAL_INFERENCE", "0") != "0":
        raise ValueError("External Ragas inference is disabled; use local models only")
    from langchain_huggingface import HuggingFaceEmbeddings, HuggingFacePipeline
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from transformers import pipeline

    pipe = pipeline("text2text-generation", model=llm_name, tokenizer=llm_name, device=-1)
    llm = LangchainLLMWrapper(HuggingFacePipeline(pipeline=pipe))
    embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name=embedding_name, model_kwargs={"device": "cpu"})
    )
    return llm, embeddings, llm_name, embedding_name


def evaluate_file(golden: Path, traces: Path, output: Path):
    cases = load_reviewed_golden(golden)
    rows = load_traces(traces, cases)
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
    except ImportError as error:
        raise SystemExit(
            "Install requirements.m4.txt to run Ragas; input validation succeeded."
        ) from error
    llm, embeddings, llm_name, embedding_name = build_local_models()
    result = evaluate(
        Dataset.from_list(rows),
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=llm,
        embeddings=embeddings,
    )
    result = {
        "ragas_version": "0.2.15",
        "llm_model": llm_name,
        "embedding_model": embedding_name,
        "inference": "local_only",
        "scores": result,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--golden", type=Path, required=True)
        parser.add_argument("--traces", type=Path, required=True)
        parser.add_argument("--output", type=Path, required=True)
        parser.add_argument("--check-inputs", action="store_true")
        arguments = parser.parse_args()
        golden_cases = load_reviewed_golden(arguments.golden)
        trace_rows = load_traces(arguments.traces, golden_cases)
        if arguments.check_inputs:
            print(f"Ragas inputs valid: {len(trace_rows)} human-reviewed cases")
        else:
            evaluate_file(arguments.golden, arguments.traces, arguments.output)
            print(f"Ragas result written to {arguments.output}")
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from error
