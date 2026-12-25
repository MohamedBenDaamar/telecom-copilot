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

from app.chat_models import Answer, ChatRequest


async def retrieve(chat, http, vector, lexical):
    from app.generation import ERROR_CODE
    from app.retrieval.hybrid import hybrid_search, preferred_sections

    codes = list(dict.fromkeys(ERROR_CODE.findall(chat.prompt)))
    # A single explicit code needs the same section coverage as a comparison.
    # Never broaden a contradictory filter, even when the prompt names a code.
    if chat.filters.code and codes and codes != [chat.filters.code]:
        return []
    if len(codes) > chat.top_k:
        return []
    if not codes:
        ranked = await hybrid_search(
            http, vector, chat.prompt, lexical, **chat.filters.model_dump()
        )
        return ranked["rrf"]

    # Give each code a turn. Section openings precede escalation instructions.
    groups = await asyncio.gather(
        *(
            hybrid_search(
                http, vector, chat.prompt, lexical, category=chat.filters.category, code=code
            )
            for code in codes
        )
    )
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


async def infer(chat: ChatRequest) -> Answer:
    from app.chat_generation import ChatInstruct, focused_evidence
    from app.generation import (
        Evidence,
        GroundedAnswerGenerator,
        complete_context,
        relevant,
    )
    from app.retrieval.corpus import CACHE
    from app.retrieval.encoder import Encoder
    from app.retrieval.hybrid import BM25, RRF_K
    from app.retrieval.index import client
    from scripts.m4_grounded_eval import answer_trace

    started = time.perf_counter()
    source = Path(os.environ.get("CHAT_SNAPSHOT", CACHE / "twilio.json"))
    snapshot = json.loads(source.read_text(encoding="utf-8"))["documents"]
    sections = {
        (doc["source"], s["section"]): s["content"] for doc in snapshot for s in doc["sections"]
    }
    async with client() as http:
        vector = Encoder().encode([chat.prompt], "query")[0]
        lexical = await BM25.from_qdrant(http)
        hits = await retrieve(chat, http, vector, lexical)
    evidence = [
        Evidence.from_hit(complete_context(hit, sections), rank)
        for rank, hit in enumerate(hits[: chat.top_k], 1)
    ]
    retrieval_ms = (time.perf_counter() - started) * 1000
    if relevant(chat.prompt, evidence):
        print("loading", flush=True)
        model = ChatInstruct()
        print("generating", flush=True)
    else:
        model = None
    row = answer_trace(
        str(chat.session_id),
        chat.prompt,
        evidence,
        model,
        GroundedAnswerGenerator(model),
        repair=True,
    )
    # Local diagnostic capture only for UUIDs explicitly armed by the browser test.
    if os.getenv("CHAT_TEST_TRACES") == "1":
        trace = CACHE / "starter-traces" / str(chat.session_id)
        if trace.with_suffix(".armed").is_file():
            from dataclasses import asdict

            row["proposal_evidence"] = (
                [asdict(item) for item in focused_evidence(chat.prompt, evidence)] if model else []
            )
            with trace.with_suffix(".json").open("x", encoding="utf-8") as out:
                json.dump(row, out, ensure_ascii=False, indent=2)
    timing = row["timing_ms"]
    # RRF has a maximum of two rank-one contributions.
    citations = [{**item, "score": item["score"] / (2 / (RRF_K + 1))} for item in row["citations"]]
    return Answer(
        status=row["status"],
        answer=row["answer"],
        citations=citations,
        abstention_reason=row["abstention_reason"],
        retrieved=len(evidence),
        retrieval_ms=round(retrieval_ms, 3),
        raw_first_token_ms=timing["first_token"],
        generation_ms=timing["generation"],
        validation_ms=timing["validation"],
    )


async def run_job(request_id, payload, writer):
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "scripts.chat_worker",
        "--job",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=512 * 1024,
    )
    print(f"{request_id} started pid={process.pid}", flush=True)
    try:
        process.stdin.write(payload)
        await process.stdin.drain()
        process.stdin.close()
        async for line in process.stdout:
            if line.strip() in (b"loading", b"generating"):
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
            if await process.wait() != 0:
                raise RuntimeError("Inference failed")
            writer.write(answer.model_dump_json().encode() + b"\n")
            await writer.drain()
            return
        raise RuntimeError("Inference produced no result")
    finally:
        if process.returncode is None:
            with suppress(ProcessLookupError):
                process.kill()
        await process.wait()
        print(f"{request_id} stopped pid={process.pid} exit={process.returncode}", flush=True)


async def serve_client(reader, writer, slots):
    request_id = None
    try:
        data = json.loads(await asyncio.wait_for(reader.readline(), timeout=10))
        if data == {"probe": "ready"}:
            writer.write(os.getenv("CHAT_COLLECTION", "").encode() + b"\n")
            await writer.drain()
            return
        request_id = UUID(data["request_id"])
        chat = ChatRequest.model_validate(data["chat"])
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
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    if sys.argv[1:] == ["--job"]:
        chat = ChatRequest.model_validate_json(sys.stdin.buffer.readline())
        print(asyncio.run(infer(chat)).model_dump_json(), flush=True)
    else:
        asyncio.run(serve())
