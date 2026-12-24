"""Verify persistence in an isolated Compose project. Never remove development volumes."""

import json
import os
import secrets
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "telecom-test-" + secrets.token_hex(6)
TOKEN = secrets.token_hex(10)
ENV = {
    **os.environ,
    "POSTGRES_PASSWORD": secrets.token_hex(24),
    "POSTGRES_USER": "telecom",
    "POSTGRES_DB": "telecom",
    "POSTGRES_PORT": "0",
    "QDRANT_PORT": "0",
}


def compose(*args: str) -> str:
    return subprocess.check_output(
        ["docker", "compose", "-p", PROJECT, "-f", "docker-compose.yml", *args],
        cwd=ROOT,
        env=ENV,
        text=True,
        timeout=180,
    ).strip()


def sql(query: str) -> str:
    return compose(
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "telecom",
        "-d",
        "telecom",
        "-At",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        query,
    )


def qdrant(method: str, suffix: str = "", body: dict | None = None):
    host = compose("port", "qdrant", "6333")
    request = Request(
        f"http://{host}/collections/probe_{TOKEN}{suffix}",
        method=method,
        headers={"Content-Type": "application/json"},
        data=json.dumps(body).encode() if body is not None else None,
    )
    with urlopen(request, timeout=8) as response:
        return json.load(response)["result"]


def verify() -> None:
    services = ("postgres", "qdrant")
    compose("up", "-d", "--wait", "--wait-timeout", "90", *services)
    before = [compose("ps", "-q", name) for name in services]
    sql(f"CREATE TABLE probe (value text); INSERT INTO probe VALUES ('{TOKEN}');")
    qdrant("PUT", body={"vectors": {"size": 2, "distance": "Cosine"}})
    point = {"id": 1, "vector": [0.2, 0.8], "payload": {"marker": TOKEN}}
    qdrant("PUT", "/points?wait=true", {"points": [point]})
    compose("up", "-d", "--force-recreate", "--wait", "--wait-timeout", "90", *services)
    after = [compose("ps", "-q", name) for name in services]
    if any(not old or not new or old == new for old, new in zip(before, after)):
        raise RuntimeError("Container recreation was not verified")
    print(compose("ps"))
    if sql("SELECT value FROM probe") != TOKEN:
        raise RuntimeError("PostgreSQL marker missing")
    if qdrant("GET", "/points/1")["payload"]["marker"] != TOKEN:
        raise RuntimeError("Qdrant marker missing")
    sql("DROP TABLE probe")
    qdrant("DELETE")
    print("PASS: both markers survived container replacement")


if __name__ == "__main__":
    try:
        verify()
    finally:
        compose("down", "--volumes", "--remove-orphans")
