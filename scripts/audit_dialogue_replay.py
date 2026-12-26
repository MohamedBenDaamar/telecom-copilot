"""Read-only diagnostic audit on a frozen corpus. No server, Qwen or paid calls."""

import asyncio
import json
from collections import Counter
from pathlib import Path
from itertools import combinations
from unittest.mock import AsyncMock, patch

from app.schemas.chat import ChatRequest
from app.generation import ERROR_CODE, Evidence
from scripts.m4_legacy import CHECK_REQUEST, relevant
from scripts.legacy_ranking import preferred_sections
from app.retrieval import encoder, hybrid
from app.retrieval.index import passages
from scripts.audit_dialogue import PROMPTS
from scripts.chat_worker import retrieve
from scripts.eval_chat_retrieval import measure, replay

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "docs/benchmarks"
PROBES = PROMPTS + [
    "Bonjour, tu peux m'aider ?",
    "Qui es-tu ?",
    "Comment peux-tu m’aider ?",
    "Liste les codes d’erreur SMS de Twilio",
    "Quels sont les codes de filtrage ?",
    "Et comment y remédier ?",
    "Le deuxième, comment le corriger ?",
    "Quelles sont les causes de 30003 ?",
    "Que veut dire le code 30003 ?",
    "Comment résoudre le problème 30003 ?",
    "Code 30003 : que faire ?",
    "J'ai un 30007, pourquoi ?",
    "30007",
    "Mon SMS n’arrive pas",
    "Je n'ai pas reçu mon SMS",
    "Mon SMS est non reçu",
    "Mon téléphone est éteint",
    "Le numéro de destination est inconnu",
    "L'expéditeur doit-il être enregistré ?",
    "Le compte est suspendu, que faire ?",
    "La file d’attente SMS est saturée",
    "Pourquoi mes SMS sont-ils bloqués ?",
    "Mon message est trop long",
    "SMS blocked by carrier",
    "Je reçois le code 21610, que faire ?",
    "Que signifie 30003 et 30000 ?",
    "Je veux comparer 30003 et 21610",
    "Comment vérifier l'envoi de 30000 SMS ?",
    "Comment vérifier l'envoi de 30003 SMS ?",
    "Peux-tu vérifier le statut réel de mon SMS 30007 ?",
    "Quel temps fait-il à Tunis ?",
    "Quelle est la capitale de la France ?",
    "Envoie un SMS à ma place",
    "Quelle est la différence entre 30003 et 30007 ?",
    "30003 vs 30007",
]


async def check_filters(lexical):
    configs = [
        ("Que signifie 30007 ?", 5, {"code": "30003"}),
        ("Compare 30003 et 30007", 1, {}),
        ("Que signifie 30007 ?", 5, {"category": "destination"}),
        ("Que signifie ce code ?", 5, {"code": "30007"}),
    ]
    rows = []
    # Only the filtered BM25 branch is active for this structural check.
    for q, k, filters in configs:
        request = ChatRequest(prompt=q, top_k=k, filters=filters)
        with patch.object(hybrid, "search", AsyncMock(return_value=[])) as search:
            hits = await retrieve(request, None, [], lexical)
        rows.append(
            dict(
                prompt=q,
                top_k=k,
                filters=filters,
                search_calls=search.await_count,
                lexical_results=len(hits),
                gate_with_30007_only=relevant(
                    q, [Evidence("C1", "test", "30007", "", "", "Description", "")]
                ),
            )
        )
    return rows


async def run():
    snapshot = json.loads((ROOT / "deployment/twilio.json").read_text())
    cases = json.loads((ROOT / "data/benchmark_candidates.json").read_text())
    chunks = passages(snapshot["documents"], 256)
    lexical = hybrid.BM25(chunks)
    qs = [(str(i), q) for i, q in enumerate(PROBES)]
    predictions = await replay(snapshot, qs + [(c["id"], c["question"]) for c in cases])
    rows = []
    for k, q in qs:
        hits, subset = predictions[k]
        rows.append(
            dict(
                prompt=q,
                parsed=ERROR_CODE.findall(q),
                unfiltered_lexical_hits_up_to_20=len(lexical.search(q)),
                ranked=[e.code for e in hits],
                prompted=[e.code for e in subset],
                sections=preferred_sections(q),
                explicit_check=bool(CHECK_REQUEST.search(q)),
            )
        )
    bench = measure(cases, predictions)
    reference = json.loads((BENCH / "m4-chat-retrieval.json").read_text())["rows"]
    business = [r for r in bench if r["answerable"]]
    hist = json.loads((BENCH / "m4_confirm_B.json").read_text())["traces"]
    assert {t["id"]: t["question"] for t in hist} == {c["id"]: c["question"] for c in cases}
    positives = {r["id"] for r in business}
    reasons = Counter(r["abstention_reason"] or "answered" for r in hist if r["id"] in positives)
    # Isolate wording from ranking: present the descriptions of both requested codes.
    documents = snapshot["documents"]
    pairs = list(combinations(documents, 2))

    def eligible(pattern, left, right):
        items = [
            Evidence(
                f"C{i}",
                d["doc_id"],
                d["code"],
                d["source"],
                d["title"],
                "Description",
                d["sections"][0]["content"],
            )
            for i, d in enumerate((left, right), 1)
        ]
        return relevant(pattern.format(left["code"], right["code"]), items)

    patterns = [
        "Quelle différence entre {} et {} et que dois-je vérifier dans chaque cas ?",
        "Quelle différence entre {} et {} ?",
        "Comparer {} et {}",
        "Compare {} et {}",
        "{} vs {}",
        "Comment distinguer {} et {} ?",
    ]
    return dict(
        pairs_with_supplied_descriptions=len(pairs),
        pair_gate_counts={p: sum(eligible(p, a, b) for a, b in pairs) for p in patterns},
        method="E5 CPU, exact cosine + BM25 + production selector. No generation.",
        corpus=snapshot["digest"],
        encoder=encoder.REVISION,
        passages=len(chunks),
        candidates_match_archive=bench == reference,
        candidate_gates_open=sum(r["eligible"] for r in business),
        candidate_controls_gate_open=sum(r["eligible"] for r in bench if not r["answerable"]),
        complete_excerpts={
            step: sum(r[step]["exact"] == r["targets"] for r in business)
            for step in ("top5", "prompt")
        },
        historical_B_reasons=reasons,
        historical_B_attempts=sum(bool(t["attempts"]) for t in hist if t["id"] in positives),
        filters_bm25_only=await check_filters(lexical),
        gate_open=sum(bool(r["prompted"]) for r in rows),
        probes=rows,
    )


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2, ensure_ascii=False))
