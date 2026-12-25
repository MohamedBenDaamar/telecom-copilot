"""Loopback MLX worker. Each connection owns one cancellable child process."""

import asyncio
import json
import os
import sys
import time
from contextlib import suppress
from uuid import UUID
from app.services.rag_engine import retrieve, cross_encoder, rank, generate, focus

from functools import lru_cache
from app.services.streaming import PREFIX, Delta, publish
from app.schemas.chat import Answer, WorkerRequest, tool_result
from app.services.web import WebResult, WebTask, summarize


@lru_cache(maxsize=1)
def instruct():
    if path := os.getenv("CHAT_CPU_MODEL"):
        from app.inference.portable import PortableModel

        return PortableModel(path)
    from app.inference.conversation import ConversationalModel

    return ConversationalModel()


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
    from app.dialogue import numbers, redact
    from app.services.orchestrator import select_tool

    started = time.perf_counter()
    chat = chat.model_copy(update={"prompt": redact(chat.prompt)})
    print("loading", flush=True)
    model = instruct()
    model.emit = publish
    print("planning", flush=True)
    plan, route = select_tool(chat, model)
    planning_ms = round((time.perf_counter() - started) * 1000, 3)
    if route.tool != "diagnose":
        from app.services.guidance import service_reply

        if route.tool == "catalogue":
            return tool_result(route, planning_ms)
        print("generating", flush=True)
        start = time.perf_counter()
        reply = service_reply(chat, route, model)
        result = tool_result(route, planning_ms, reply)
        result.generation_ms = (time.perf_counter() - start) * 1000
        return result

    from app.retrieval.index import client

    print("retrieving", flush=True)
    started = time.perf_counter()
    explicit, question, _ = numbers(chat.prompt)
    references = [c for c in route.codes if c not in explicit]
    if references:
        question += "\nCodes concernés : " + ", ".join(references)
    # A reformulation is a search hint only. The question and identifiers stay user-owned.
    query = question + ("\n" + plan.query if plan.query else "")
    sections_by_topic = {
        "meaning": ("Description",),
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
    print("reranking", flush=True)
    evidence, trace = await rank(
        query, hits, route.codes, sections_by_topic[plan.topic], chat.top_k, cross_encoder()
    )
    evidence, trace = focus(evidence, trace, route.codes, plan.topic)
    retrieval_ms = (time.perf_counter() - started) * 1000
    eligible = bool(evidence) and set(route.codes) <= {e.code for e in evidence}
    if eligible:
        print("generating", flush=True)
    model.topic = plan.topic
    model.history = (
        tuple(h.model_dump() for h in chat.history[-2:]) if plan.reference != "none" else ()
    )
    result, first, generation, validation = generate(
        question, evidence, model, plan.topic in ("both", "check"), eligible
    )
    model.topic = "specific"
    model.history = ()
    return Answer(
        status=result.status,
        route=route,
        planning_ms=planning_ms,
        answer=result.answer,
        citations=list(result.citations),
        ranking=trace,
        abstention_reason=result.abstention_reason,
        retrieved=len(evidence),
        retrieval_ms=round(retrieval_ms, 3),
        raw_first_token_ms=first,
        generation_ms=generation,
        validation_ms=validation,
    )


_idle: list[asyncio.subprocess.Process] = []


async def terminate(process):
    if process.returncode is None:
        with suppress(ProcessLookupError):
            process.kill()
    await process.wait()


async def run_job(request_id, payload, writer, *, web=False):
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
            if web:
                result = WebResult.model_validate_json(line)
                if not warm and await process.wait() != 0:
                    raise RuntimeError("Web synthesis failed")
                writer.write(result.model_dump_json().encode() + b"\n")
                await writer.drain()
                recycle = warm and process.returncode is None
                return
            if line.startswith(PREFIX):
                Delta.model_validate_json(line[len(PREFIX) :])
                writer.write(line)
                await writer.drain()
                continue
            if line.strip() in (
                b"loading",
                b"planning",
                b"retrieving",
                b"reranking",
                b"generating",
            ):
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
        web = "web" in data
        chat = (
            WebTask.model_validate(data["web"])
            if web
            else WorkerRequest.model_validate(data["chat"])
        )
        payload = chat.model_dump_json().encode() + b"\n"

        async def scheduled():
            async with slots:
                if web:
                    await run_job(request_id, payload, writer, web=True)
                else:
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
    portable = bool(os.getenv("CHAT_CPU_MODEL"))
    if portable:
        # Preflight in a child so that inference weights are released before serving.
        probe = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "scripts.chat_worker", "--preflight"
        )
        if await probe.wait() != 0:
            raise RuntimeError("Missing or incompatible CPU model files")
    slots = asyncio.Semaphore(1 if portable else 2)
    port = int(os.getenv("CHAT_WORKER_PORT", "8768"))
    server = await asyncio.start_server(
        lambda reader, writer: serve_client(reader, writer, slots),
        os.getenv("CHAT_BIND", "127.0.0.1"),
        port,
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
        if json.loads(data).get("kind") == "web":
            print(
                summarize(WebTask.model_validate_json(data), instruct()).model_dump_json(),
                flush=True,
            )
            if not loop:
                break
            continue
        chat = WorkerRequest.model_validate_json(data)
        print(asyncio.run(infer(chat)).model_dump_json(), flush=True)
        del chat, data
        if not loop:
            break


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    if sys.argv[1:] == ["--preflight"]:
        encoder().encode(["SMS"], "query")
        cross_encoder()
        instruct().complete("SMS", 2)
    elif sys.argv[1:] in (["--job"], ["--loop"]):
        run_child(sys.argv[1:] == ["--loop"])
    else:
        asyncio.run(serve())
