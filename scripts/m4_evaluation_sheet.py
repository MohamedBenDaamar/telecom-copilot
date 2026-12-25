"""Summarize measured campaign receipts after inference. All durations are milliseconds."""

import argparse
import hashlib
import math
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.benchmark import timings
from app.retrieval.corpus import DATA
from scripts.m4_grounded_eval import evidence_hash
from scripts.ragas_eval import ANSWER_METRICS, CONTEXT_METRICS, load_traces, load_reviewed_golden


def quantiles(values):
    if not values:
        return "—"
    stats = timings(values)
    return f"{stats['median_ms']:.1f} / {stats['p95_ms']:.1f}"


METRICS = ANSWER_METRICS + CONTEXT_METRICS


def quality_line(mode, receipt, scores, outcomes):
    if not scores:
        return f"| {mode} | — | — | — | — | — |"
    report = json.loads(scores.read_text())
    if (
        report["trace_receipt_sha256"] != hashlib.sha256(receipt.read_bytes()).hexdigest()
        or report["outcomes"] != outcomes
        or set(report["scores"]) != set(outcomes["answered"] + outcomes["missed"])
    ):
        raise ValueError(f"Ragas report does not match configuration {mode}")
    for identifier, row in report["scores"].items():
        expected = CONTEXT_METRICS if identifier in outcomes["missed"] else METRICS
        if set(row) != set(expected):
            raise ValueError(f"Invalid metric population for {identifier}")
    cells = []
    for metric in METRICS:
        values = [row[metric] for row in report["scores"].values() if row.get(metric) is not None]
        if not all(math.isfinite(v) and 0 <= v <= 1 for v in values):
            raise ValueError(f"Invalid Ragas score for {mode}/{metric}")
        summary = report["metrics"][metric]
        count = len(report["scores"]) if metric in CONTEXT_METRICS else len(outcomes["answered"])
        mean = sum(values) / len(values) if values else None
        if (
            summary["eligible"] != count
            or summary["scored"] != len(values)
            or (summary["mean"] is None) != (mean is None)
            or (mean is not None and not math.isclose(summary["mean"], mean))
        ):
            raise ValueError(f"Ragas summary mismatch for {mode}/{metric}")
        cells.append(f"{mean:.3f} ({len(values)}/{count})" if values else f"— (0/{count})")
    return "| " + " | ".join([mode, report["llm_model"], *cells]) + " |"


def render(cases, paths, quality=None):
    if quality and quality.get("S") and not paths.get("S"):
        raise ValueError("Missing trace receipt for S")
    modes = "ABCSD" if paths.get("S") else "ABCD"
    headers = [
        "# Fiche d’évaluation M4 · Comparaison des configurations",
        "",
        "Les dénominateurs utilisent les annotations du jeu de questions après l’inférence. "
        "Les comptages indiquent les réponses retenues par les contrôles automatiques. "
        f"Références relues dans ce jeu : {sum(c.get('human_reviewed') is True for c in cases)}/{len(cases)}.",
        "",
        "| Configuration | Couverture traitables | Abstentions totales | Abstentions hors périmètre | Premier jeton requête (médiane / p95, ms) | Réponse complète (médiane / p95, ms) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    rows = {}
    receipts = {}
    reasons = []
    durations = []
    replay_durations = []
    quality_rows = []
    quality = quality or {}
    for mode in modes:
        path = paths.get(mode)
        if not path:
            if quality.get(mode):
                raise ValueError(f"Missing trace receipt for {mode}")
            quality_rows.append(quality_line(mode, None, None, None))
            headers.append(f"| {mode} | Non exécutée | — | — | — | — |")
            continue
        doc = json.loads(path.read_text())
        traces = doc["traces"]
        if doc["configuration"] != mode or evidence_hash(traces) != doc["evidence_sha256"]:
            raise ValueError(f"Invalid evidence or configuration {mode}")
        _, outcomes = load_traces(path, cases)
        quality_rows.append(quality_line(mode, path, quality.get(mode), outcomes))
        receipts[mode] = doc
        rows[mode] = {row["id"]: row for row in traces}
        answered = len(outcomes["answered"])
        missed = len(outcomes["missed"])
        correct = len(outcomes["correct_abstention"])
        false = len(outcomes["false_answer"])
        clocks = [row["timing_ms"] for row in traces]
        ttft = [t["request_first_token"] for t in clocks if t["request_first_token"] is not None]
        total = [t["complete_response"] for t in clocks]
        first_from_evidence = [t["first_token"] for t in clocks if t["first_token"] is not None]
        model_work = [t["generation"] + t["validation"] for t in clocks]
        replay_durations.append(
            f"| {mode} | {quantiles(first_from_evidence)} | {quantiles(model_work)} |"
        )
        breakdown = []
        for stage in (
            "embedding",
            "retrieval_parallel",
            "fusion",
            "reranking",
            "generation",
            "validation",
        ):
            measured = [clock[stage] for clock in clocks if stage in clock]
            breakdown.append(quantiles(measured) if any(measured) else "—")
        durations.append("| " + " | ".join([mode, *breakdown]) + " |")
        scope = f"{correct}/{correct + false}" if correct + false else "—"
        headers.append(
            f"| {mode} | {answered}/{answered + missed} | {missed + correct}/{len(traces)} | {scope} | {quantiles(ttft)} (n={len(ttft)}) | {quantiles(total)} (n={len(total)}) |"
        )
        counts = Counter(t["abstention_reason"] for t in traces if t["status"] == "abstained")
        reasons.append(
            f"- {mode} · " + ", ".join(f"{reason} ({n})" for reason, n in sorted(counts.items()))
        )
    if "D" in receipts:
        if (
            "B" not in receipts
            or receipts["D"]["evidence_sha256"] != receipts["B"]["evidence_sha256"]
            or receipts["D"]["source_receipt_sha256"]
            != hashlib.sha256(paths["B"].read_bytes()).hexdigest()
        ):
            raise ValueError("D must replay this precise B receipt")
    headers.extend(
        [
            "",
            "A utilise la recherche dense, B la fusion RRF et C la fusion suivie du réordonnancement BAAI. S privilégie la section adaptée dans les résultats de B. D rejoue les preuves figées de B avec OpenAI. "
            "Le premier jeton correspond au premier contenu brut du modèle, avant validation. La réponse complète inclut les nouvelles tentatives et les contrôles. "
            "Pour D, les chronomètres démarrent avec les preuves déjà disponibles. Les poids et l’index lexical sont chargés avant le chronométrage.",
            "",
            "## Durées par étape",
            "",
            "Médiane et p95 en millisecondes sur toutes les requêtes de chaque mode. Les abstentions avant génération contribuent zéro à la génération et au contrôle. Le p95 est la valeur au rang plafond de 0,95 × n. Les temps de recherche excluent l’encodage.",
            "",
            "| Mode | Encodage | Recherche | Fusion | Réordonnancement | Génération | Validation |",
            "|---|---:|---:|---:|---:|---:|---:|",
            *durations,
            "",
            "## Comparaison sur preuves disponibles",
            "",
            "Ces durées ont le même périmètre pour B et D. Le premier contenu est mesuré parmi les requêtes qui produisent du texte. Le cumul génération et validation comprend les reprises et vaut zéro pour une abstention avant le modèle.",
            "",
            "| Mode | Premier contenu après remise des preuves (médiane / p95, ms) | Génération + validation (médiane / p95, ms) |",
            "|---|---:|---:|",
            *replay_durations,
            "",
            "## Motifs d’abstention",
            "",
            *reasons,
            "",
            "## Qualité Ragas",
            "",
            "Chaque cellule indique la moyenne et le nombre de scores finis sur les cas admissibles. La précision et le rappel du contexte couvrent toutes les questions traitables, abstentions comprises. La fidélité et la pertinence couvrent les réponses aux questions traitables. Le tiret indique une mesure indisponible.",
            "",
            "| Configuration | Juge | Fidélité | Pertinence de la réponse | Précision du contexte | Rappel du contexte |",
            "|---|---|---:|---:|---:|---:|",
            *quality_rows,
            "",
            "## Décisions par question",
            "",
            "| Question | " + " | ".join(modes) + " |",
            "|---|" + "---|" * len(modes),
        ]
    )
    for case in cases:
        cells = []
        for mode in modes:
            row = rows.get(mode, {}).get(case["id"])
            cells.append((row["abstention_reason"] or "Réponse") if row else "—")
        headers.append("| " + " | ".join([case["id"], *cells]) + " |")
    return "\n".join(headers) + "\n"


if __name__ == "__main__":
    modes = "ABCSD"
    parser = argparse.ArgumentParser(description=__doc__)
    for mode in modes:
        parser.add_argument("--" + mode.lower(), type=Path, required=mode in "ABC")
        parser.add_argument("--ragas-" + mode.lower(), type=Path)
    parser.add_argument("--dataset", type=Path, default=DATA / "benchmark_candidates.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    quality = {m: getattr(args, "ragas_" + m.lower()) for m in modes}
    cases = (
        load_reviewed_golden(args.dataset)
        if any(quality.values())
        else json.loads(args.dataset.read_text())
    )
    sheet = render(cases, {m: getattr(args, m.lower()) for m in modes}, quality)
    args.output.write_text(sheet, encoding="utf-8")
