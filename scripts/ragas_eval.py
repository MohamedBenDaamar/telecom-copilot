"""Run Ragas only against a completed, human-reviewed M4 evaluation set.

This command intentionally fails closed: candidate questions or traces cannot
be turned into published quality scores.  CI can use ``--check-inputs`` to
validate the shape without importing Ragas or making model/API calls.
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.generation import CITATION, ERROR_CODE, NativeInstruct, sentences
from scripts.m4_hosted import OPENAI_URL, require_openai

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
        if not isinstance(case.get("answerable"), bool):
            raise ValueError(f"Missing answerability for {case['id']}")
        if case.get("human_reviewed") is not True or not case.get("reviewed_on"):
            raise ValueError(f"Human review is incomplete for {case.get('id', '<unknown>')}")
        if date.fromisoformat(case["reviewed_on"]) > date.today():
            raise ValueError(f"Future human review date for {case['id']}")
        if case.get("answerable") is True:
            if not case.get("reference", "").strip() or not case.get("sources"):
                raise ValueError(f"Reference or sources missing for {case.get('id', '<unknown>')}")
        elif case.get("sources"):
            raise ValueError(f"Out-of-scope case has sources: {case.get('id', '<unknown>')}")
        if case.get("review_decision") != "ACCEPTED":
            raise ValueError(f"Review decision is not accepted for {case.get('id', '<unknown>')}")
        matches = [URL.fullmatch(source) for source in case.get("sources", [])]
        if not all(matches):
            raise ValueError(f"Invalid source URL for {case['id']}")
        source_codes = {match.group("code") for match in matches}
        if source_codes != set(case.get("expected_codes", [])):
            raise ValueError(f"Golden sources do not match expected codes: {case['id']}")
    return cases


def load_traces(path: Path, cases: list[dict]):
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("questions_sha256") != fingerprint(cases):
        raise ValueError("Trace receipt is stale for this golden question set")
    if document.get("evidence_status") != "blind_predictions":
        raise ValueError("Regenerate traces with the blind inference pipeline")
    traces = document["traces"]
    if not isinstance(traces, list) or len(traces) != len(cases):
        raise ValueError("Trace count does not match the golden question count")
    if document.get("configuration") in ("A", "B", "C", "D", "S"):
        from scripts.m4_grounded_eval import evidence_hash

        if evidence_hash(traces) != document.get("evidence_sha256"):
            raise ValueError("Campaign evidence fingerprint mismatch")
        for trace in traces:
            proof = trace["evidence"]
            if (
                len(proof) != 5
                or len({item["passage_id"] for item in proof}) != len(proof)
                or [item["content"] for item in proof] != trace["contexts"]
                or [item["code"] for item in proof] != trace["retrieved_codes"]
            ):
                raise ValueError(f"Invalid campaign evidence for {trace['id']}")
    trace_ids = [trace.get("id") for trace in traces]
    if len(trace_ids) != len(set(trace_ids)):
        raise ValueError("Trace IDs must be unique")
    by_id = {trace.get("id"): trace for trace in traces}
    case_ids = {case["id"] for case in cases}
    if set(by_id) != case_ids:
        raise ValueError("Trace IDs do not match golden IDs")
    rows = []
    outcomes = {"answered": [], "missed": [], "correct_abstention": [], "false_answer": []}
    for case in cases:
        trace = by_id.get(case["id"])
        if not trace:
            raise ValueError(f"Missing grounded trace for {case['id']}")
        if trace.get("question") != case["question"]:
            raise ValueError(f"Trace question mismatch for {case['id']}")
        if "expected_codes" in trace and trace["expected_codes"] != case.get("expected_codes", []):
            raise ValueError(f"Trace expected codes mismatch for {case['id']}")
        contexts = trace.get("contexts")
        if trace.get("status") == "guidance":
            if (
                document.get("configuration") != "V2"
                or not case["answerable"]
                or (trace.get("route") or {}).get("tool") != "clarify"
                or trace.get("retrieved") != 0
                or any(
                    trace.get(k) != []
                    for k in ("ranking", "contexts", "retrieved_codes", "evidence", "citations")
                )
                or trace.get("abstention_reason") is not None
                or not trace.get("answer", "").strip()
                or CITATION.search(trace["answer"])
            ):
                raise ValueError(f"Invalid clarification for {case['id']}")
            outcomes["missed"].append(case["id"])
            outcomes.setdefault("no_retrieval", []).append(case["id"])
            rows.append({"user_input": case["question"], "retrieved_contexts": []})
            continue
        if (
            not isinstance(contexts, list)
            or not contexts
            or not all(isinstance(t, str) and t.strip() for t in contexts)
        ):
            raise ValueError(f"Missing contexts for {case['id']}")
        evidence = trace.get("evidence")
        if evidence is not None:
            if [item["content"] for item in evidence] != contexts:
                raise ValueError(f"Context differs from structured evidence for {case['id']}")
            for index, item in enumerate(evidence, 1):
                match = URL.fullmatch(item["source"])
                if not match or item["citation_id"] != f"C{index}" or match["code"] != item["code"]:
                    raise ValueError(f"Invalid retrieved evidence for {case['id']}")
        if case["answerable"]:
            rows.append(
                {
                    "user_input": case["question"],
                    **({"response": trace["answer"]} if trace["status"] == "answered" else {}),
                    "reference": case["reference"],
                    "retrieved_contexts": [
                        f"{item['citation_id']} | {item['title']} | {item['section']} | {item['content']}"
                        for item in evidence
                    ]
                    if evidence is not None
                    else contexts,
                }
            )
        if trace.get("status") == "abstained":
            if (
                trace.get("citations") != []
                or not trace.get("abstention_reason")
                or not trace.get("answer", "").strip()
                or CITATION.search(trace["answer"])
            ):
                raise ValueError(f"Invalid abstention for {case['id']}")
            outcomes["missed" if case["answerable"] else "correct_abstention"].append(case["id"])
            continue
        if trace.get("status") != "answered":
            raise ValueError(f"Invalid status for {case['id']}")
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
            index = int(citation["citation_id"][1:]) - 1
            if evidence is not None and (index >= len(evidence) or citation != evidence[index]):
                raise ValueError(f"Citation differs from retrieved evidence for {case['id']}")
            codes = trace.get("retrieved_codes")
            if codes is not None and (
                len(codes) != len(contexts)
                or index >= len(codes)
                or codes[index] != citation["code"]
            ):
                raise ValueError(f"Citation code differs from retrieved code for {case['id']}")
            if index >= len(contexts) or citation.get("content") != contexts[index]:
                raise ValueError(f"Citation passage is absent from contexts for {case['id']}")
        code_by_marker = {item["citation_id"]: item["code"] for item in citations}
        for sentence in sentences(trace["answer"]):
            markers = [f"C{m.group('number')}" for m in CITATION.finditer(sentence)]
            if not markers or set(ERROR_CODE.findall(sentence)) - {
                code_by_marker[m] for m in markers
            }:
                raise ValueError(f"Invalid claim citation for {case['id']}")
        outcomes["answered" if case["answerable"] else "false_answer"].append(case["id"])
    return rows, outcomes


def build_local_models():
    """Configure local-only Ragas models; never fall back to a paid provider."""
    if os.getenv("RAGAS_EXTERNAL_INFERENCE", "0") != "0":
        raise ValueError(
            "External Ragas inference is disabled; use the explicit hosted judge option"
        )
    return build_judge()


def build_judge(*, openai_model=None, allow_openai=False):
    from app.retrieval.encoder import Encoder, MODEL

    llm_name = NativeInstruct.qwen_3b if openai_model is None else openai_model
    key = "local" if openai_model is None else require_openai(allow_openai, openai_model)
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"
    from langchain_openai import ChatOpenAI
    from langchain_core.embeddings import Embeddings
    from langchain_core.messages import SystemMessage
    from langchain_core.prompt_values import ChatPromptValue
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    import httpx

    class LocalEmbeddings(Embeddings):
        def __init__(self):
            self.encoder = Encoder()

        def embed_documents(self, texts):
            return self.encoder.encode(texts, "passage")

        def embed_query(self, text):
            return self.encoder.encode([text], "query")[0]

    class LocalJudge(LangchainLLMWrapper):
        def get_temperature(self, n):
            # Select MLX greedy decoding explicitly. Ragas otherwise sends 1e-8.
            return 0.0

        @staticmethod
        def json_task(prompt):
            instruction = (
                "Respond to the final input only. Return exactly one short JSON object "
                "matching the specified output schema. Omit the schema, examples and explanation."
            )
            return ChatPromptValue(messages=[SystemMessage(instruction), *prompt.to_messages()])

        def generate_text(self, prompt, *args, **kwargs):
            return super().generate_text(self.json_task(prompt), *args, **kwargs)

        async def agenerate_text(self, prompt, *args, **kwargs):
            return await super().agenerate_text(self.json_task(prompt), *args, **kwargs)

    wrapper = LocalJudge if openai_model is None else LangchainLLMWrapper
    llm = wrapper(
        ChatOpenAI(
            model=llm_name,
            temperature=0,
            max_tokens=1024,
            base_url="http://127.0.0.1:8767/v1" if openai_model is None else OPENAI_URL,
            api_key=key,
            max_retries=0,
            http_client=httpx.Client(trust_env=False),
            # Ragas 0.2.15 runs each batch on a fresh event loop.
            http_async_client=httpx.AsyncClient(
                trust_env=False, limits=httpx.Limits(max_keepalive_connections=0)
            ),
        )
    )
    return llm, LangchainEmbeddingsWrapper(LocalEmbeddings()), llm_name, MODEL


ANSWER_METRICS = ("faithfulness", "answer_relevancy")
CONTEXT_METRICS = ("context_precision", "context_recall")


def evaluate_populations(rows, score_batch):
    """Keep every retrieval, omitting abstention text from all judge inputs."""
    answered = [i for i, row in enumerate(rows) if "response" in row]
    scores = [{} for _ in rows]
    summaries = {}
    retrieved = [i for i, row in enumerate(rows) if row.get("retrieved_contexts") != []]
    for names, indices in ((CONTEXT_METRICS, retrieved), (ANSWER_METRICS, answered)):
        batch = [rows[i] for i in indices]
        if names == CONTEXT_METRICS:
            batch = [{k: v for k, v in row.items() if k != "response"} for row in batch]
        result = score_batch(batch, names) if batch else []
        for index, record in zip(indices, result, strict=True):
            for name in names:
                value = record.get(name)
                scores[index][name] = value if value is not None and math.isfinite(value) else None
        for name in names:
            values = [scores[i][name] for i in indices if scores[i][name] is not None]
            summaries[name] = {
                "scored": len(values),
                "eligible": len(indices),
                "mean": sum(values) / len(values) if values else None,
            }
    return scores, summaries


def resume_scores(batch, names, folder, score_batch):
    """Keep completed measurements, including missing values, across interruptions."""
    results = []
    for i, row in enumerate(batch, 1):
        key = fingerprint([row, names])
        path = folder / f"{names[0]}-{key}.json"
        if not path.exists():
            print(f"Ragas {names[0]} + {names[1]} · {i}/{len(batch)}", flush=True)
            (values,) = score_batch([row], names)
            scores = {
                name: float(values[name])
                if values.get(name) is not None and math.isfinite(values[name])
                else None
                for name in names
            }
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"key": key, "scores": scores}, allow_nan=False))
            tmp.replace(path)
        saved = json.loads(path.read_text())
        if saved["key"] != key or set(saved["scores"]) != set(names):
            raise ValueError(f"Invalid saved result: {path}")
        results.append(saved["scores"])
    return results


def measure_rows(rows, *, openai_model=None, allow_openai=False, checkpoint=None):
    if openai_model is not None:
        require_openai(allow_openai, openai_model)
    if not rows:
        from app.generation import NativeInstruct
        from app.retrieval.encoder import MODEL

        empty = {
            name: {"scored": 0, "eligible": 0, "mean": None}
            for name in ("faithfulness", "answer_relevancy", "context_precision", "context_recall")
        }
        return [], empty, openai_model or NativeInstruct.qwen_3b, MODEL
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    try:
        from ragas import EvaluationDataset, RunConfig, evaluate
        from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
    except ImportError as error:
        raise SystemExit(
            "Install requirements.m4.txt to run Ragas; input validation succeeded."
        ) from error
    llm, embeddings, llm_name, embedding_name = (
        build_local_models()
        if openai_model is None
        else build_judge(openai_model=openai_model, allow_openai=allow_openai)
    )
    available = {
        m.name: m for m in (faithfulness, answer_relevancy, context_precision, context_recall)
    }

    def score_batch(batch, names):
        return evaluate(
            EvaluationDataset.from_list(batch),
            metrics=[available[name] for name in names],
            llm=llm,
            embeddings=embeddings,
            run_config=RunConfig(max_workers=1, max_retries=1, timeout=180),
        ).scores

    def run(batch, names):
        if checkpoint is None:
            return score_batch(batch, names)
        return resume_scores(batch, names, checkpoint, score_batch)

    scores, summaries = evaluate_populations(rows, run)
    return scores, summaries, llm_name, embedding_name


def evaluate_file(
    golden: Path,
    traces: Path,
    output: Path,
    *,
    openai_model=None,
    allow_openai=False,
    checkpoint=None,
):
    if output.exists():
        raise FileExistsError(output)
    cases = load_reviewed_golden(golden)
    rows, outcomes = load_traces(traces, cases)
    scores, summaries, llm_name, embedding_name = measure_rows(
        rows,
        openai_model=openai_model,
        allow_openai=allow_openai,
        checkpoint=checkpoint,
    )
    eligible_ids = [case["id"] for case in cases if case["answerable"]]
    result = {
        "ragas_version": "0.2.15",
        "llm_model": llm_name,
        "embedding_model": embedding_name,
        "inference": "openai_judge_local_embeddings" if openai_model is not None else "local_only",
        "trace_receipt_sha256": hashlib.sha256(traces.read_bytes()).hexdigest(),
        "scores": dict(zip(eligible_ids, scores, strict=True)),
        "metrics": summaries,
        "outcomes": outcomes,
        "answerable_count": len(outcomes["answered"]) + len(outcomes["missed"]),
        "answerable_coverage": len(outcomes["answered"]) / len(eligible_ids),
        "missing_scores": {
            name: [key for key, value in row.items() if value is None]
            for name, row in zip(eligible_ids, scores, strict=True)
            if any(value is None for value in row.values())
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    return result


def smoke(output):
    """Exercise the actual Ragas statement and entailment Pydantic prompts."""
    import asyncio

    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    from ragas.metrics import Faithfulness
    from ragas.metrics._faithfulness import StatementGeneratorInput, NLIStatementInput

    async def probe():
        llm, _, model, _ = build_local_models()
        metric = Faithfulness(llm=llm)
        question = "Where is the parcel?"
        context = "The parcel is in Paris."
        statements = await metric.statement_generator_prompt.generate(
            data=StatementGeneratorInput(question=question, answer=context), llm=llm
        )
        if not statements.statements:
            raise ValueError("Empty Ragas statement list")
        claims = [*statements.statements, "The parcel is in London."]
        verdicts = await metric.nli_statements_prompt.generate(
            data=NLIStatementInput(context=context, statements=claims), llm=llm
        )
        if [item.verdict for item in verdicts.statements] != [1] * len(statements.statements) + [0]:
            raise ValueError("Synthetic supported/contradicted statements misclassified")
        return {
            "purpose": "synthetic parser smoke",
            "model": model,
            "context": context,
            "statements": statements.model_dump(),
            "verdicts": verdicts.model_dump(),
        }

    result = asyncio.run(probe())
    row = {
        "user_input": "Où est le colis ?",
        "response": "Le colis se trouve à Paris [C1].",
        "reference": "Le colis est à Paris.",
        "retrieved_contexts": [result["context"]],
    }
    scores, _, _, embedding = measure_rows([row])
    result["synthetic_input"] = row
    result["embedding_model"] = embedding
    result["finite_metric_outputs"] = {name: value is not None for name, value in scores[0].items()}
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    if len(result["finite_metric_outputs"]) != 4 or not all(
        result["finite_metric_outputs"].values()
    ):
        raise ValueError("At least one synthetic metric failed; inspect the saved diagnostic")


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--golden", type=Path)
        parser.add_argument("--traces", type=Path)
        parser.add_argument(
            "--openai-judge-model",
            help="Opt in to an independent hosted chat evaluator with --allow-openai",
        )
        parser.add_argument("--allow-openai", action="store_true")
        parser.add_argument("--smoke", action="store_true")
        parser.add_argument("--output", type=Path)
        parser.add_argument("--check-inputs", action="store_true")
        arguments = parser.parse_args()
        if (arguments.smoke or not arguments.check_inputs) and not arguments.output:
            parser.error("Provide --output for a smoke test or evaluation")
        if arguments.smoke and (arguments.allow_openai or arguments.openai_judge_model):
            parser.error("The synthetic smoke uses the local evaluator")
        if arguments.allow_openai != bool(arguments.openai_judge_model):
            parser.error("Use --openai-judge-model and --allow-openai together")
        if arguments.smoke:
            smoke(arguments.output)
            sys.exit(0)
        if not arguments.golden or not arguments.traces:
            parser.error("Provide --golden and --traces for evaluation")
        golden_cases = load_reviewed_golden(arguments.golden)
        trace_rows, outcomes = load_traces(arguments.traces, golden_cases)
        if arguments.check_inputs:
            print(json.dumps(outcomes))
        else:
            evaluate_file(
                arguments.golden,
                arguments.traces,
                arguments.output,
                openai_model=arguments.openai_judge_model,
                allow_openai=arguments.allow_openai,
            )
            print(f"Ragas result written to {arguments.output}")
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from error
