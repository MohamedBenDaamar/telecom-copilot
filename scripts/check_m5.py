"""Local Docker + MLX checks. Run once, then compare the same sessions after restart."""

import argparse
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import httpx

API = "http://127.0.0.1:8000"
STREAM = "/api/v1/chat/stream"
LOG = Path("data/cache/m5-worker.log")
FILTERED = {
    "prompt": "Quels contrôles effectuer sur le téléphone pour le code 30003 ?",
    "filters": {"category": "destination", "code": "30003"},
}
COMPARE = {
    "prompt": "Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?"
}


def now():
    return datetime.now(timezone.utc).isoformat()


def elapsed(start):
    return round((time.perf_counter() - start) * 1000, 3)


async def stream(payload, start, generating=None, cancel=False):
    proc = await asyncio.create_subprocess_exec(
        "curl",
        "-fsSN",
        "--max-time",
        "200",
        API + STREAM,
        "-H",
        "Content-Type: application/json",
        "-d",
        json.dumps(payload),
        stdout=asyncio.subprocess.PIPE,
    )
    frames = []
    try:
        async for raw in proc.stdout:
            line = raw.decode().strip()
            if line.startswith("event: "):
                event = line[7:]
            if not line.startswith("data: "):
                continue
            data = json.loads(line[6:])
            frames.append({"event": event, "ms": elapsed(start), "data": data})
            if event == "status" and data["phase"] == "generating":
                if generating:
                    generating.set()
                if cancel:
                    await asyncio.sleep(1)
                    proc.terminate()
                    await proc.wait()
                    return {"input": payload, "frames": frames, "disconnect_ms": elapsed(start)}
        assert await proc.wait() == 0
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    assert not cancel
    assert re.fullmatch(
        r"status(?: status)* sources(?: token)+ done", " ".join(f["event"] for f in frames)
    ), frames
    done = frames[-1]["data"]
    assert done["session_id"] == payload["session_id"] and UUID(done["request_id"])
    assert done["timing_ms"]["validated"] <= done["timing_ms"]["first_public_token"]
    return {"input": payload, "frames": frames}


async def history(client, session):
    response = await client.get(f"/api/v1/sessions/{session}/history")
    response.raise_for_status()
    return response.json()


async def check_cancel(client):
    case = await stream(FILTERED, time.perf_counter(), cancel=True)
    ids = case["frames"][0]["data"]
    rid = ids["request_id"]
    start = time.perf_counter()
    for _ in range(100):
        lines = [s for s in LOG.read_text().splitlines() if s.startswith(rid + " ")]
        if lines and "exit=-9" in lines[-1]:
            break
        await asyncio.sleep(0.1)
    assert any("disconnect" in s for s in lines) and "exit=-9" in lines[-1], lines
    assert lines[-1].split()[2] == lines[0].split()[2]
    case.update(worker=lines, observed_stop_ms_after_curl_exit=elapsed(start))
    case["history"] = await history(client, ids["session_id"])
    assert case["history"] == []
    return case


async def campaign(client):
    report = {"started": now()}
    points = await client.get("http://127.0.0.1:6333/collections/sms_current")
    report["points"] = points.json()["result"]["points_count"]
    assert report["points"] == 239
    report["swagger"] = (await client.get("/docs")).status_code
    report["invalid_top_k"] = (
        await client.post(STREAM, json={"prompt": "Test", "top_k": 21})
    ).status_code
    assert (report["swagger"], report["invalid_top_k"]) == (200, 422)
    report["cancelled"] = await check_cancel(client)
    session = str(uuid4())
    other = str(uuid4())
    ready = [asyncio.Event(), asyncio.Event()]
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = [
            group.create_task(stream({**case, "session_id": sid}, start, flag))
            for sid, case, flag in zip([session, other], [FILTERED, COMPARE], ready, strict=True)
        ]
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in ready)), timeout=90)
        probe = time.perf_counter()
        health = await client.get("/health")
        health.raise_for_status()
        report["health"] = {
            "body": health.json(),
            "duration_ms": elapsed(probe),
            "at_ms": elapsed(start),
        }
    runs = [task.result() for task in tasks]
    assert report["health"]["at_ms"] < min(r["frames"][-1]["ms"] for r in runs)
    assert runs[0]["frames"][-1]["data"]["status"] == "answered"
    report["parallel"] = runs
    outside = await stream(
        {"prompt": "Quelle météo demain à Tunis ?", "session_id": session}, time.perf_counter()
    )
    assert outside["frames"][-1]["data"]["status"] == "abstained"
    report["outside"] = outside
    primary = await history(client, session)
    secondary = await history(client, other)
    assert len(primary) == 2 and len(secondary) == 1
    rows = primary + secondary
    for case in [*runs, outside]:
        frames = case["frames"]
        done = frames[-1]["data"]
        row = next(r for r in rows if r["request_id"] == done["request_id"])
        assert row["prompt"] == case["input"]["prompt"]
        assert (
            row["session_id"] == case["input"]["session_id"]
            and row["result"]["status"] == done["status"]
        )
        assert row["result"]["answer"] == "".join(
            f["data"]["text"] for f in frames if f["event"] == "token"
        )
        assert row["result"]["citations"] == next(
            f["data"]["sources"] for f in frames if f["event"] == "sources"
        )
    report["history"] = rows
    report["finished"] = now()
    return report


async def verify(client, path):
    before = json.loads(path.read_text())
    rows = []
    for sid in dict.fromkeys(r["session_id"] for r in before["history"]):
        rows.extend(await history(client, sid))
    assert rows == before["history"]
    cancelled = before["cancelled"]["frames"][0]["data"]["session_id"]
    assert await history(client, cancelled) == []
    return {
        "checked": now(),
        "identical_history": True,
        "cancelled_history_empty": True,
        "request_ids": [r["request_id"] for r in rows],
        "passages": [c["passage_id"] for r in rows for c in r["result"]["citations"]],
    }


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    async with httpx.AsyncClient(base_url=API, trust_env=False) as client:
        report = await verify(client, args.verify) if args.verify else await campaign(client)
    with args.output.open("x") as out:
        json.dump(report, out, indent=2, ensure_ascii=False)
        out.write("\n")
    print(args.output)


if __name__ == "__main__":
    asyncio.run(main())
