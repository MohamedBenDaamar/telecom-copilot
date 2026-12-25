"""Resumable, local-only collection and scoring for the reviewed dialogue benchmark."""

import argparse
import hashlib
import re
import json
import os
import subprocess
import time
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from statistics import median
from uuid import uuid4

import httpx

from app.catalogue import verified_passages
from app.generation import NativeInstruct
from scripts.campaign_v2 import live_turn, trace
from scripts.check_scope import check_cases
from scripts.ragas_eval import evaluate_file, fingerprint, load_reviewed_golden, load_traces

GOLDEN = Path("data/benchmark_golden.json")
JUDGE = NativeInstruct.qwen_3b
API = "http://127.0.0.1:18000"


def save(path, value):
    if path.exists():
        if json.loads(path.read_text()) != value:
            raise ValueError(f"Changed receipt: {path}")
        return
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    tmp.replace(path)


def collect_cases(client, cases, folder, *, saved_only=False):
    records = []
    for i, case in enumerate(cases, 1):
        path = folder / f"turn-{i:02}.json"
        if not path.exists():
            if saved_only:
                raise FileNotFoundError(f"Reprise sans génération, tour absent : {path}")
            print(f"Dialogue {i}/{len(cases)} · {case['id']}", flush=True)
            done, citations = live_turn(client, str(uuid4()), case["question"])
            save(path, dict(id=case["id"], done=done, citations=citations))
        turn = json.loads(path.read_text())
        done = turn["done"]
        if turn["id"] != case["id"] or done["prompt"] != case["question"]:
            raise ValueError(f"Unrelated turn at {path}")
        print(case["id"], done["status"], done["timing_ms"]["total"], "ms")
        records.append(turn)
    if saved_only:
        for field in ("session_id", "request_id"):
            ids = {t["done"].get(field) for t in records}
            if not all(ids) or len(ids) != len(records):
                raise ValueError(f"Missing or reused {field}")
    # Preserve all real outcomes even if one is ineligible for official scoring.
    traces = []
    for case, turn in zip(cases, records, strict=True):
        done = turn["done"]
        row = trace(case, done, turn["citations"])
        if done["retrieved"] != len(row["contexts"]):
            raise ValueError(f"Missing evidence: {case['id']}")
        traces.append(dict(**row, timing_ms=done["timing_ms"]))
    path = folder / "blind.json"
    save(
        path,
        dict(
            configuration="V2",
            questions_sha256=fingerprint(cases),
            evidence_status="blind_predictions",
            traces=traces,
        ),
    )
    _, outcomes = load_traces(path, cases)
    print(
        f"Réponses {len(outcomes['answered'])}/{len(cases)} · médiane totale",
        median(t["timing_ms"]["total"] for t in traces),
        "ms",
    )
    if outcomes.get("no_retrieval"):
        print("Sans recherche, compté comme échec", outcomes["no_retrieval"])
    return path


@contextmanager
def judge(folder):
    health = "http://127.0.0.1:8767/health"
    with httpx.Client(trust_env=False, timeout=2) as client, (folder / "mlx.log").open("a") as log:
        try:
            client.get(health)
        except httpx.ConnectError:
            pass
        else:
            raise RuntimeError("Port 8767 occupé. Aucun envoi au service existant.")
        server = subprocess.Popen(
            [
                os.environ["MLX_PYTHON"],
                "-m",
                "mlx_lm.server",
                "--model",
                JUDGE,
                "--host",
                "127.0.0.1",
                "--port",
                "8767",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError(f"Échec du démarrage MLX. Voir {log.name}")
                try:
                    if client.get(health).status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(1)
            else:
                raise TimeoutError(f"MLX indisponible. Voir {log.name}")
            yield
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def source_fingerprint(revision):
    paths = ["app", "scripts", "deployment/twilio.json", "requirements.m4.txt"]
    if revision:
        if not re.fullmatch("[0-9a-f]{7,40}", revision):
            raise ValueError("Expected the Git hash of the original collection")
        cmd = [
            "git",
            "ls-tree",
            "-r",
            "--format=%(objectmode) %(objectname) 0%x09%(path)",
            revision,
            "--",
            *paths,
        ]
    else:
        cmd = ["git", "ls-files", "-s", *paths]
    return fingerprint(subprocess.check_output(cmd, text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--score-only",
        metavar="GIT_REVISION",
        help="Use existing turns only. Never call the chat API.",
    )
    parser.add_argument("--check-inputs", action="store_true", help="Validate saved turns and stop")
    args = parser.parse_args()
    if args.check_inputs and not args.score_only:
        parser.error("--check-inputs requires --score-only")
    check_cases(GOLDEN, True)
    cases = load_reviewed_golden(GOLDEN)
    if version("ragas") != "0.2.15" or len(verified_passages()) != 239:
        raise ValueError("Vérifier la version Ragas et l’index SMS")
    from app.retrieval.encoder import CACHE, REVISION

    for name in ("tokenizer.json", "onnx/model_quantized.onnx"):
        if not (CACHE / REVISION / name).is_file():
            raise FileNotFoundError(name)
    repo = Path.home() / ".cache/huggingface/hub" / ("models--" + JUDGE.replace("/", "--"))
    revision = NativeInstruct.revisions[JUDGE]
    if (repo / "refs/main").read_text().strip() != revision or not (
        repo / "snapshots" / revision / "model.safetensors"
    ).is_file():
        raise ValueError("Révision du juge MLX indisponible")
    subprocess.run(
        [
            "git",
            "diff",
            "--exit-code",
            "HEAD",
            "--",
            "app",
            "scripts",
            "deployment/twilio.json",
            "requirements.m4.txt",
            str(GOLDEN),
        ],
        check=True,
    )
    manifest = dict(
        questions=fingerprint(cases),
        corpus=fingerprint(verified_passages()),
        source=source_fingerprint(args.score_only),
        judge=revision,
        encoder=REVISION,
        ragas=version("ragas"),
    )
    folder = Path("data/cache") / ("ragas-v2-" + fingerprint(manifest)[:16])
    print("Dossier de reprise", folder)
    if args.score_only:
        if json.loads((folder / "manifest.json").read_text()) != manifest:
            raise ValueError("Le manifeste ne correspond pas à cette campagne.")
        receipt = collect_cases(None, cases, folder, saved_only=True)
        if args.check_inputs:
            return
    else:
        folder.mkdir(parents=True, exist_ok=True)
        save(folder / "manifest.json", manifest)
        with httpx.Client(base_url=API, trust_env=False, timeout=300) as client:
            receipt = collect_cases(client, cases, folder)
    output = folder / "ragas.json"
    if not output.exists():
        print("Démarrage du juge local", JUDGE)
        with judge(folder):
            evaluate_file(GOLDEN, receipt, output, checkpoint=folder)
    result = json.loads(output.read_text())
    if result["trace_receipt_sha256"] != hashlib.sha256(receipt.read_bytes()).hexdigest():
        raise ValueError("Le résultat ne correspond pas aux traces.")
    print(json.dumps(result["metrics"], indent=2))
    print("Résultats", output)
    if result["missing_scores"] or not result["outcomes"]["answered"]:
        raise SystemExit(f"Mesures incomplètes. Voir {output}")
    print("Fidélité ≥ 0,85", result["metrics"]["faithfulness"]["mean"] >= 0.85)


if __name__ == "__main__":
    main()
