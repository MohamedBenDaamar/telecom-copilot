"""RAG independent of HTTP transport, benchmark fixtures and reference answers."""

import asyncio
import os
from itertools import zip_longest
import math
import time
from functools import lru_cache
from dataclasses import replace

from app.catalogue import verified_passages
from app.generation import Evidence, GroundedAnswerGenerator
from app.retrieval.hybrid import CANDIDATE_LIMIT, CrossEncoder


@lru_cache(maxsize=1)
def cross_encoder():
    path = os.getenv("CHAT_BGE_MODEL")
    return CrossEncoder(path) if path else CrossEncoder()


def calibrated_score(logit: float) -> float:
    if not math.isfinite(logit):
        raise ValueError("Non-finite relevance")
    return 1 / (1 + math.exp(-max(-700.0, logit)))


async def rank(query, hits, codes, preferred, limit, model):
    """Reconcile document/section coverage with BGE scores inside the RRF candidate pool."""
    pool = hits[:CANDIDATE_LIMIT]
    if not pool:
        return [], []
    registry = verified_passages()
    if any(registry.get(str(h["id"])) != h["payload"] for h in pool):
        raise ValueError("Unverified indexed passage")
    if len({h["id"] for h in pool}) != len(pool):
        raise ValueError("Duplicate candidates")
    scores = await asyncio.to_thread(model.score, query, pool)
    ordered = [
        {**h, "rerank_score": float(score), "score": calibrated_score(score)}
        for h, score in zip(pool, scores, strict=True)
    ]
    ordered.sort(key=lambda h: (-h["rerank_score"], -h["rrf_score"], str(h["id"])))
    chosen: list[dict] = []
    # Reserve one passage per explicit subject before satisfying additional requested sections.
    for section in [*preferred, None]:
        for code in codes:
            if any(
                h["payload"]["code"] == code
                and (section is None or h["payload"]["section"] == section)
                for h in chosen
            ):
                continue
            # Prefer the beginning of a section for broad definitions and first checks.
            candidates = ordered
            if section and (len(codes) > 1 or "Description" in preferred):
                candidates = sorted(ordered, key=lambda hit: hit["payload"]["offset"] != 0)
            match = next(
                (
                    h
                    for h in candidates
                    if h["payload"]["code"] == code
                    and (section is None or h["payload"]["section"] == section)
                ),
                None,
            )
            if match:
                chosen.append(match)
    required = [next((h for h in chosen if h["payload"]["code"] == c), None) for c in codes]
    selected = [h for h in required if h]
    for hit in chosen + ordered:
        if len(selected) >= limit:
            break
        if hit not in selected:
            selected.append(hit)
    selected = [h for h in ordered if h in selected]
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


def focus(evidence, trace, codes, topic):
    """Reduce the top-k context, keeping rank order and per-code coverage."""
    if not evidence:
        return evidence, trace
    sections = {
        "meaning": ("Description",),
        "both": ("Description", "Possible solutions"),
        "check": ("Description", "Possible solutions"),
    }.get(topic, ())
    # A possible cause may need a check or qualification from another section.
    # Keep the bounded ranked set for that topic, as for other specific requests.
    keep = set()
    if not codes or not sections or (topic == "check" and len(evidence) <= 3):
        return evidence, trace
    if topic == "check" and len(codes) > 1:
        sections = ("Possible solutions",)
    for code in codes:
        group = [e for e in evidence if e.code == code]
        for section in sections:
            matches = [e for e in group if e.section == section]
            if not matches:
                continue
            # Follow the section generator's exact choice for definitions and comparisons.
            if len(codes) > 1 or topic == "meaning":
                keep.add(min(matches, key=lambda e: e.offset).passage_id)
            else:
                keep.update(e.passage_id for e in matches)
        if group and not any(e.passage_id in keep for e in group):
            keep.add(group[0].passage_id)
    chosen = [e for e in evidence if e.passage_id in keep]
    positions = {e.passage_id: i for i, e in enumerate(chosen, 1)}
    return (
        [replace(e, citation_id=f"C{i}") for i, e in enumerate(chosen, 1)],
        [dict(row, selected=positions.get(row["passage_id"])) for row in trace],
    )


def generate(question, evidence, model, require_check, eligible):
    guard = GroundedAnswerGenerator(model, require_check=require_check)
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
        reason = result.abstention_reason
        if not reason or reason == "generator_abstained":
            break
    return result, first, generation, validation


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
