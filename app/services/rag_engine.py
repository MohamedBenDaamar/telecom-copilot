"""RAG independent of HTTP transport, benchmark fixtures and reference answers."""

import asyncio
import os
from itertools import zip_longest
import math
import time
from functools import lru_cache

from app.catalogue import verified_passages
from app.generation import ERROR_CODE, Evidence, GroundedAnswerGenerator
from app.retrieval.hybrid import CANDIDATE_LIMIT, CrossEncoder


@lru_cache(maxsize=1)
def cross_encoder():
    path = os.getenv("CHAT_BGE_MODEL")
    return CrossEncoder(path) if path else CrossEncoder()


def calibrated_score(logit: float) -> float:
    if not math.isfinite(logit):
        raise ValueError("Non-finite relevance")
    return 1 / (1 + math.exp(-max(-700.0, logit)))


def comparison_scores(question, pool, model):
    """Score passages with their own document title, without competing identifiers."""
    groups: dict[str, list] = {}
    for hit in pool:
        groups.setdefault(hit["payload"]["code"], []).append(hit)
    intent = ERROR_CODE.sub("", question)
    scores = {}
    for hits in groups.values():
        query = intent + "\n" + hits[0]["payload"]["title"]
        for hit, score in zip(hits, model.score(query, hits), strict=True):
            scores[hit["id"]] = score
    return [scores[h["id"]] for h in pool]


def comparison_selection(ordered, codes, limit):
    """Cover distinct source regions per subject before filling with nearby matches."""
    groups: dict[str, dict[str, dict]] = {code: {} for code in codes}
    for hit in ordered:
        p = hit["payload"]
        # The best matching child determines the parent's rank. Prefer its
        # self-contained opening to a fragment that begins mid-sentence.
        sections = groups[p["code"]]
        if p["section"] not in sections or p["offset"] == 0:
            sections[p["section"]] = hit
    chosen: set[str] = set()
    for batch in zip_longest(*(s.values() for s in groups.values())):
        for h in sorted((x for x in batch if x), key=lambda x: -x["rerank_score"]):
            if len(chosen) == limit:
                return chosen
            chosen.add(h["id"])
    return chosen


async def rank(query, hits, codes, limit, model, *, question=None):
    """Rank by relevance, reserving one result per requested identifier within the budget."""
    pool = hits[:CANDIDATE_LIMIT]
    if not pool:
        return [], []
    registry = verified_passages()
    if any(registry.get(str(h["id"])) != h["payload"] for h in pool):
        raise ValueError("Unverified indexed passage")
    if len({h["id"] for h in pool}) != len(pool):
        raise ValueError("Duplicate candidates")
    comparison = len(codes) > 1
    if comparison:
        if len(set(codes)) > limit:
            raise ValueError("Too many requested identifiers")
        if any(h["payload"]["code"] not in codes for h in pool):
            raise ValueError("Unexpected comparison subject")
        scores = await asyncio.to_thread(comparison_scores, question or query, pool, model)
    else:
        scores = await asyncio.to_thread(model.score, query, pool)
    ordered = [
        {**h, "rerank_score": float(score), "score": calibrated_score(score)}
        for h, score in zip(pool, scores, strict=True)
    ]
    ordered.sort(key=lambda h: (-h["rerank_score"], -h["rrf_score"], str(h["id"])))
    chosen = comparison_selection(ordered, codes, limit) if comparison else set()
    if not comparison and codes:
        first = next((h for h in ordered if h["payload"]["code"] in codes), None)
        if first:
            chosen.add(first["id"])
    for hit in ordered:
        if len(chosen) >= limit:
            break
        chosen.add(hit["id"])
    selected = [h for h in ordered if h["id"] in chosen]
    trace = [
        dict(
            passage_id=str(h["id"]),
            dense=h["dense_score"],
            bm25=h["bm25_score"],
            rrf=h["rrf_score"],
            logit=h["rerank_score"],
            rank=i,
            selected=selected.index(h) + 1 if h in selected else None,
        )
        for i, h in enumerate(ordered, 1)
    ]
    return [Evidence.from_hit(h, i) for i, h in enumerate(selected, 1)], trace


def generate(question, evidence, model, eligible):
    guard = GroundedAnswerGenerator(model)
    if not eligible:
        return guard.validate(question, evidence, "[ABSTAIN]"), None, 0.0, 0.0
    first = None
    generation = validation = 0.0
    reason = None
    for attempt in range(2):
        raw, token, ms = model.generate_with_timings(question, evidence, repair_reason=reason)
        if first is None:
            first = token
        generation += ms
        start = time.perf_counter()
        result = guard.validate(question, evidence, raw)
        validation += (time.perf_counter() - start) * 1000
        if not result.abstention_reason or result.abstention_reason == "generator_abstained":
            break
        reason = dict(error=result.abstention_reason, **guard.feedback)
    return result, first, generation, validation


async def retrieve(chat, http, vector, lexical, *, name=None, codes=None):
    from app.retrieval.hybrid import hybrid_search

    scope = {"name": name} if name else {}
    if codes is None:
        codes = list(dict.fromkeys(ERROR_CODE.findall(chat.prompt)))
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

    # Interleave candidate lists so a single document cannot monopolize the pool.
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
    ordered = [group["rrf"] for group in groups]
    return [hit for batch in zip_longest(*ordered) for hit in batch if hit]
