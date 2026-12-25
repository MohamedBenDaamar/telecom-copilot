"""Loopback MLX worker. Each connection owns one cancellable child process."""

import asyncio
import json
import os
import sys
import time
from contextlib import suppress
from pathlib import Path
from uuid import UUID
from itertools import zip_longest

from functools import lru_cache
from app.schemas.chat import Answer, WorkerRequest, tool_result


async def retrieve(chat, http, vector, lexical, *, name=None, preferred=None, codes=None):
    from app.generation import ERROR_CODE
    from app.retrieval.hybrid import hybrid_search, preferred_sections

    scope = {"name": name} if name else {}
    if codes is None:
        codes = list(dict.fromkeys(ERROR_CODE.findall(chat.prompt)))
    # A single explicit code needs the same section coverage as a comparison.
    # Never broaden a contradictory filter, even when the prompt names a code.
    if chat.filters.code and codes and codes != [chat.filters.code]:
        return []
    if len(codes) > chat.top_k:
        return []
    if not codes:
        ranked = await hybrid_search(
            http, vector, chat.prompt, lexical, **scope, **chat.filters.model_dump()
        )
        return ranked["rrf"]

    # Give each code a turn. Section openings precede escalation instructions.
    groups = await asyncio.gather(
        *(
            hybrid_search(
                http,
                vector,
                chat.prompt,
                lexical,
                category=chat.filters.category,
                code=code,
                **scope,
            )
            for code in codes
        )
    )
    if preferred is None:
        preferred = preferred_sections(chat.prompt)
    ordered = []
    for group in groups:
        hits = group["rrf"]
        leading = []
        for section in reversed(preferred):
            matches = [h for h in hits if h["payload"]["section"] == section]
            if matches:
                leading.append(min(matches, key=lambda h: h["payload"]["offset"]))
        ordered.append(leading + [h for h in hits if h not in leading])
    return [hit for batch in zip_longest(*ordered) for hit in batch if hit]


@lru_cache(maxsize=1)
def instruct():
    from app.chat_generation import ChatInstruct

    return ChatInstruct()


@lru_cache(maxsize=1)
def encoder():
    from app.retrieval.encoder import Encoder

    return Encoder()


# Only the immutable corpus can be reused. Never retain prompts or completions.
_indexes = {}


async def index_for_turn(http):
    from app.retrieval.hybrid import BM25
    from app.retrieval.index import ALIAS, api

    aliases = (await api(http, "GET", "/aliases"))["aliases"]
    current = next((a["collection_name"] for a in aliases if a["alias_name"] == ALIAS), None)
    if not current or current != os.getenv("CHAT_COLLECTION", current):
        raise RuntimeError("Index unavailable")
    if current not in _indexes:
        lexical = await BM25.from_qdrant(http, name=current)
        _indexes.clear()
        _indexes[current] = lexical
    return current, _indexes[current]


async def infer(chat: WorkerRequest) -> Answer:
    from app.dialogue import SIMPLE, numbers, plan_turn, resolve, redact
    from app.navigation import navigation

    started = time.perf_counter()
    chat = chat.model_copy(update={"prompt": redact(chat.prompt)})
    model = None
    if not SIMPLE.fullmatch(chat.prompt):
        print("planning", flush=True)
    plan = navigation(chat.prompt, chat.history, encoder)
    if plan is None:
        print("loading", flush=True)
        model = instruct()
        plan = plan_turn(chat.prompt, chat.history, model)
    route = resolve(chat, plan, chat.history)
    planning_ms = round((time.perf_counter() - started) * 1000, 3)
    if route.tool != "diagnose":
        return tool_result(route, planning_ms)

    from app.chat_generation import focused_evidence
    from app.generation import Evidence, GroundedAnswerGenerator, complete_context
    from app.retrieval.corpus import CACHE
    from app.retrieval.hybrid import RRF_K
    from app.retrieval.index import client, passages
    from scripts.m4_grounded_eval import answer_trace

    if model is None:
        print("loading", flush=True)
        model = instruct()
    print("retrieving", flush=True)
    started = time.perf_counter()
    source = Path(os.environ.get("CHAT_SNAPSHOT", "deployment/twilio.json"))
    snapshot = json.loads(source.read_text(encoding="utf-8"))["documents"]
    sections = {
        (doc["source"], s["section"]): s["content"] for doc in snapshot for s in doc["sections"]
    }
    expected = {p["id"]: p["payload"] for p in passages(snapshot, 256)}
    explicit, question, _ = numbers(chat.prompt)
    references = [c for c in route.codes if c not in explicit]
    if references:
        question += "\nCodes concernés : " + ", ".join(references)
    # A reformulation is a search hint only. The question and identifiers stay user-owned.
    query = question + ("\n" + plan.query if plan.query else "")
    sections_by_topic = {
        "cause": ("Possible causes",),
        "check": ("Possible solutions",),
        "both": ("Possible solutions", "Description"),
        "specific": (),
    }
    async with client() as http:
        name, lexical = await index_for_turn(http)
        vector = encoder().encode([query], "query")[0]
        hits = await retrieve(
            chat.model_copy(update={"prompt": query}),
            http,
            vector,
            lexical,
            name=name,
            preferred=sections_by_topic.get(plan.topic),
            codes=route.codes,
        )
    evidence = []
    for rank, hit in enumerate(hits[: chat.top_k], 1):
        if expected.get(str(hit["id"])) != hit["payload"]:
            raise ValueError("Unverified indexed passage")
        evidence.append(Evidence.from_hit(complete_context(hit, sections), rank))
    retrieval_ms = (time.perf_counter() - started) * 1000
    eligible = bool(evidence) and set(route.codes) <= {e.code for e in evidence}
    if eligible:
        print("generating", flush=True)
        model.full_context = plan.topic in ("specific", "cause") or plan.reference != "none"
    row = answer_trace(
        str(chat.session_id),
        question,
        evidence,
        model,
        GroundedAnswerGenerator(model, require_check=plan.topic in ("both", "check")),
        repair=True,
        eligible=eligible,
    )
    model.raw_output = []
    # Local diagnostic capture only for UUIDs explicitly armed by the browser test.
    if os.getenv("CHAT_TEST_TRACES") == "1":
        trace = CACHE / "starter-traces" / str(chat.session_id)
        if trace.with_suffix(".armed").is_file():
            from dataclasses import asdict

            row["proposal_evidence"] = (
                [
                    asdict(item)
                    for item in (
                        evidence if model.full_context else focused_evidence(question, evidence)
                    )
                ]
                if eligible
                else []
            )
            with trace.with_suffix(".json").open("x", encoding="utf-8") as out:
                json.dump(row, out, ensure_ascii=False, indent=2)
    timing = row["timing_ms"]
    # RRF has a maximum of two rank-one contributions.
    citations = [{**item, "score": item["score"] / (2 / (RRF_K + 1))} for item in row["citations"]]
    return Answer(
        status=row["status"],
        route=route,
        planning_ms=planning_ms,
        answer=row["answer"],
        citations=citations,
        abstention_reason=row["abstention_reason"],
        retrieved=len(evidence),
        retrieval_ms=round(retrieval_ms, 3),
        raw_first_token_ms=timing["first_token"],
        generation_ms=timing["generation"],
        validation_ms=timing["validation"],
    )


_idle: list[asyncio.subprocess.Process] = []


async def terminate(process):
    if process.returncode is None:
        with suppress(ProcessLookupError):
            process.kill()
    await process.wait()


async def run_job(request_id, payload, writer):
    warm = os.getenv("CHAT_KEEP_WARM") == "1"
    recycle = False
    while warm and _idle and _idle[-1].returncode is not None:
        await _idle.pop().wait()
    process = (
        _idle.pop()
        if warm and _idle
        else await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "scripts.chat_worker",
            "--loop" if warm else "--job",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            limit=512 * 1024,
        )
    )
    print(f"{request_id} started pid={process.pid}", flush=True)
    try:
        process.stdin.write(payload)
        await process.stdin.drain()
        if not warm:
            process.stdin.close()
        async for line in process.stdout:
            if line.strip() in (b"loading", b"planning", b"retrieving", b"generating"):
                print(f"{request_id} {line.decode().strip()} pid={process.pid}", flush=True)
                writer.write(line)
                await writer.drain()
                continue
            answer = Answer.model_validate_json(line)
            print(
                f"{request_id} result={answer.status} reason={answer.abstention_reason or '-'} "
                f"retrieved={answer.retrieved}",
                flush=True,
            )
            if not warm and await process.wait() != 0:
                raise RuntimeError("Inference failed")
            writer.write(answer.model_dump_json().encode() + b"\n")
            await writer.drain()
            recycle = warm and process.returncode is None
            return
        raise RuntimeError("Inference produced no result")
    finally:
        if recycle:
            _idle.append(process)
        else:
            await terminate(process)
            print(f"{request_id} stopped pid={process.pid} exit={process.returncode}", flush=True)


async def serve_client(reader, writer, slots):
    request_id = None
    try:
        data = json.loads(await asyncio.wait_for(reader.readline(), timeout=10))
        if data == {"probe": "ready"}:
            writer.write(os.getenv("CHAT_COLLECTION", "development").encode() + b"\n")
            await writer.drain()
            return
        request_id = UUID(data["request_id"])
        chat = WorkerRequest.model_validate(data["chat"])
        payload = chat.model_dump_json().encode() + b"\n"

        async def scheduled():
            async with slots:
                await run_job(request_id, payload, writer)

        job = asyncio.create_task(scheduled())
        disconnect = asyncio.create_task(reader.read(1))
        try:
            done, _ = await asyncio.wait(
                [job, disconnect], return_when=asyncio.FIRST_COMPLETED, timeout=180
            )
            if job in done:
                await job
            else:
                print(
                    f"{request_id} {'disconnect' if disconnect in done else 'timeout'}", flush=True
                )
        finally:
            for task in (job, disconnect):
                if not task.done():
                    task.cancel()
            await asyncio.gather(job, disconnect, return_exceptions=True)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        print(f"{request_id} failed {type(exc).__name__}", flush=True)
    finally:
        writer.close()


async def serve():
    slots = asyncio.Semaphore(2)
    port = int(os.getenv("CHAT_WORKER_PORT", "8768"))
    server = await asyncio.start_server(
        lambda reader, writer: serve_client(reader, writer, slots), "127.0.0.1", port
    )
    print(f"Chat worker listening on 127.0.0.1:{port}", flush=True)
    try:
        async with server:
            await server.serve_forever()
    finally:
        while _idle:
            await terminate(_idle.pop())


def run_child(loop):
    while data := sys.stdin.buffer.readline():
        chat = WorkerRequest.model_validate_json(data)
        print(asyncio.run(infer(chat)).model_dump_json(), flush=True)
        del chat, data
        if not loop:
            break


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    if sys.argv[1:] in (["--job"], ["--loop"]):
        run_child(sys.argv[1:] == ["--loop"])
    else:
        asyncio.run(serve())
