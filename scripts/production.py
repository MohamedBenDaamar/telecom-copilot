"""Prepare the native worker or build the production index from the same frozen inputs."""

import argparse
import asyncio
import hashlib
import json
import os
import platform
import secrets
import sys
from pathlib import Path

from app.retrieval.corpus import CACHE, DATA, digest, verify
from app.retrieval.encoder import REVISION, Encoder, download
from app.retrieval.index import ALIAS, client, ingest, inventory, passages, publish

ROOT = DATA.parent
SNAPSHOT = ROOT / "deployment" / "twilio.json"
CORPUS = "7e5ba506dfad5efa2c76660344b91ffb16c389a3fb9d7742e1c18f3bfa9327ec"
COLLECTION = "sms_256_e15495ddb49b9df98d44"
FILES = {
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
}
QWEN_SHA = "2a73c6c248601ab904e035548abd8e6abb65ea27dcb5f342fb0a8910eb44173f"


def read_snapshot(path=SNAPSHOT):
    saved = json.loads(path.read_text(encoding="utf-8"))
    docs = saved["documents"]
    verify(docs)
    if saved["digest"] != CORPUS or digest(docs) != CORPUS:
        raise ValueError("Production snapshot differs from M2")
    return docs


def check_file(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected contents in {path.name}")
    print(path.name, path.stat().st_size, "bytes", flush=True)


def check_encoder(fetch=False):
    for name, checksum in FILES.items():
        path = download(name) if fetch else CACHE / REVISION / name
        check_file(path, checksum)


def configure(path):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        if not any(
            line.startswith("PROD_POSTGRES_PASSWORD=") and line.split("=", 1)[1].strip()
            for line in path.read_text().splitlines()
        ):
            raise ValueError(
                "Existing .env preserved. Use a separate production archive."
            ) from None
    else:
        with os.fdopen(fd, "w") as out:
            out.write(f"PROD_POSTGRES_PASSWORD={secrets.token_hex(32)}\n")


async def index(docs):
    check_encoder()
    expected = {p["id"]: p["payload"] for p in passages(docs, 256)}
    if len(expected) != 239:
        raise ValueError("Unexpected passage count")
    async with client() as http:
        name, count = await ingest(http, Encoder(), docs, 256)
        if name != COLLECTION or count != len(expected):
            raise RuntimeError("Production collection mismatch")
        await publish(http, name)
        if await inventory(http, ALIAS) != expected:
            raise RuntimeError("Published alias differs from snapshot")
        print(f"{CORPUS} {len(docs)} documents, {count} passages, {ALIAS} -> {name}")


def check_reranker(prepare=False):
    from huggingface_hub import snapshot_download
    from app.retrieval.hybrid import RERANKER_MODEL, CrossEncoder

    path = snapshot_download(
        RERANKER_MODEL,
        revision="2cfc18c9415c912f9d8155881c133215df768a70",
        cache_dir=str(CACHE / "huggingface/hub"),
        local_files_only=not prepare,
        allow_patterns=["*.json", "*.model", "model.safetensors"],
    )
    check_file(
        Path(path) / "model.safetensors",
        "ced967c45fd1902eb92716c9ceeca7c95a936770ea9db611f5a841b926e33fbd",
    )
    if not prepare:
        CrossEncoder(path)
    os.environ["CHAT_BGE_MODEL"] = str(path)
    return path


def native(prepare, *, models_only=False):
    if (sys.platform, platform.machine()) != ("darwin", "arm64"):
        raise RuntimeError("The production inference worker requires Apple Silicon and macOS")
    if prepare:
        if not models_only:
            configure(ROOT / ".env")
    else:
        os.environ["HF_HUB_OFFLINE"] = "1"
    check_encoder(fetch=prepare)
    from huggingface_hub import constants, snapshot_download
    from app.generation import NativeInstruct

    model = NativeInstruct.qwen_4b
    revision = NativeInstruct.revisions[model]
    directory = Path(snapshot_download(model, revision=revision, local_files_only=not prepare))
    check_file(directory / "model.safetensors", QWEN_SHA)
    # The reranker may set HF_HOME for its own files. A new Python
    # process must still resolve Qwen in the cache checked above.
    if not prepare:
        os.environ.setdefault("HF_HUB_CACHE", str(constants.HF_HUB_CACHE))
    check_reranker(prepare)
    if prepare:
        print("Prepared", model, revision, flush=True)
        return

    # Exercise both runtimes before advertising readiness. exec releases the preflight weights.
    Encoder().encode(["SMS"], "query")
    text, first, _ = NativeInstruct().complete("Réponds simplement oui.", 8)
    if not text or first is None:
        raise RuntimeError("MLX preflight failed")
    print("MLX, BGE and E5 preflight passed", revision, flush=True)
    os.environ.update(
        CHAT_COLLECTION=COLLECTION,
        CHAT_WORKER_PORT="18768",
        CHAT_SNAPSHOT=str(SNAPSHOT),
        CHAT_TEST_TRACES="0",
        QDRANT_URL="http://127.0.0.1:16333",
    )
    os.execv(sys.executable, [sys.executable, "-m", "scripts.chat_worker"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "prepare-models", "serve", "index"])
    action = parser.parse_args().action
    documents = read_snapshot()
    if action == "index":
        asyncio.run(index(documents))
    else:
        native(action in ("prepare", "prepare-models"), models_only=action == "prepare-models")
