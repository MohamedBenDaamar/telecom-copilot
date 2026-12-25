"""Lexical, dense and cross-encoder retrieval for the indexed passages."""

import asyncio
import math
import os
import re
from collections import Counter

from .corpus import CACHE
from .index import ALIAS, input_text, inventory, search

RRF_K = 60
CANDIDATE_LIMIT = 20
RESULT_LIMIT = 5
RERANKER_MODEL = "BAAI/bge-reranker-base"
TOKEN = re.compile(r"\w+", re.UNICODE)


def tokens(value: str) -> list[str]:
    """Tokenize codes and words without dropping accents or exact digits."""
    return TOKEN.findall(value.casefold())


class BM25:
    """Small in-memory BM25 index for the 239-passage development corpus."""

    def __init__(self, points: list[dict], k1: float = 1.5, b: float = 0.75):
        if not points:
            raise ValueError("BM25 requires at least one passage")
        self.points = points
        self.k1 = k1
        self.b = b
        self.terms = [tokens(input_text(point)) for point in points]
        self.frequencies = [Counter(terms) for terms in self.terms]
        self.lengths = [len(terms) for terms in self.terms]
        self.average_length = sum(self.lengths) / len(self.lengths)
        document_frequency: Counter[str] = Counter()
        for terms in self.terms:
            document_frequency.update(set(terms))
        count = len(points)
        self.idf = {
            term: math.log(1 + (count - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in document_frequency.items()
        }

    @classmethod
    async def from_qdrant(cls, http, name: str = ALIAS):
        points = await inventory(http, name)
        return cls(
            [{"id": identifier, "payload": payload} for identifier, payload in points.items()]
        )

    def search(
        self,
        query: str,
        *,
        category: str | None = None,
        code: str | None = None,
        limit: int = CANDIDATE_LIMIT,
    ):
        if not query.strip():
            return []
        if not 1 <= limit <= CANDIDATE_LIMIT:
            raise ValueError(f"limit must be between 1 and {CANDIDATE_LIMIT}")
        query_terms = tokens(query)
        scored = []
        for point, frequency, length in zip(
            self.points, self.frequencies, self.lengths, strict=True
        ):
            if category and point["payload"]["category"] != category:
                continue
            if code and point["payload"]["code"] != code:
                continue
            score = 0.0
            for term in query_terms:
                if term not in frequency:
                    continue
                denominator = frequency[term] + self.k1 * (
                    1 - self.b + self.b * length / self.average_length
                )
                score += self.idf.get(term, 0.0) * frequency[term] * (self.k1 + 1) / denominator
            if score:
                scored.append({"id": point["id"], "score": score, "payload": point["payload"]})
        scored.sort(key=lambda hit: (-hit["score"], hit["id"]))
        return scored[:limit]


def rrf(dense: list[dict], lexical: list[dict], *, k: int = RRF_K, limit: int = CANDIDATE_LIMIT):
    """Fuse ranks by stable passage ID, retaining both input ranks for tracing."""
    if k <= 0:
        raise ValueError("RRF k must be positive")
    if not 1 <= limit <= CANDIDATE_LIMIT:
        raise ValueError(f"limit must be between 1 and {CANDIDATE_LIMIT}")
    fused: dict[str, dict] = {}
    for source, hits in (("dense", dense), ("bm25", lexical)):
        for rank, hit in enumerate(hits[:limit], 1):
            row = fused.setdefault(
                hit["id"],
                {
                    "id": hit["id"],
                    "payload": hit["payload"],
                    "dense_rank": None,
                    "bm25_rank": None,
                    "dense_score": None,
                    "bm25_score": None,
                    "rrf_score": 0.0,
                },
            )
            row[f"{source}_rank"] = rank
            row[f"{source}_score"] = hit["score"]
            row["rrf_score"] += 1 / (k + rank)
    rows = sorted(fused.values(), key=lambda hit: (-hit["rrf_score"], hit["id"]))
    for row in rows:
        row["score"] = row["rrf_score"]
    return rows[:limit]


def preferred_sections(query: str) -> tuple[str, ...]:
    definition = re.search(
        r"signifi|veut dire|signal[eé]|défini|diagnostic|prouve|déduire|différence|distinguer"
        r"|qu.est.ce que|^\s*(?:code |erreur )?3\d{4}\s*\??$",
        query,
        re.I,
    )
    troubleshooting = re.search(
        r"vérifi|contrôl|test|prépar|résou|corrig|faire|répéter|surveill|retrouv|"
        r"comment|réessai|réessay|noter|dépann|solution|procédure",
        query,
        re.I,
    )
    sections = []
    if troubleshooting:
        sections.append("Possible solutions")
    if definition:
        sections.append("Description")
    return tuple(sections)


def section_rank(query: str, fused: list[dict]) -> list[dict]:
    """Promote intent matches within RRF candidates, retaining their original scores."""
    preferred = preferred_sections(query)
    if not preferred:
        return fused
    codes = list(dict.fromkeys(re.findall(r"\b3\d{4}\b", query)))
    if not codes:
        # Keep the code at each rank for symptom-only queries.
        groups: dict[str, list[dict]] = {}
        for hit in fused:
            groups.setdefault(hit["payload"]["code"], []).append(hit)
        ordered = {
            code: iter(sorted(hits, key=lambda h: h["payload"]["section"] not in preferred))
            for code, hits in groups.items()
        }
        return [next(ordered[hit["payload"]["code"]]) for hit in fused]

    matches = [hit for hit in fused if hit["payload"]["code"] in codes]
    # Give each requested code one slot per intent before filling from RRF.
    promoted = []
    for section in preferred:
        for code in codes:
            for hit in matches:
                if hit["payload"]["code"] == code and hit["payload"]["section"] == section:
                    promoted.append(hit)
                    break
    selected = {h["id"] for h in promoted}
    remaining = [h for h in matches if h["id"] not in selected]
    remaining.sort(key=lambda h: h["payload"]["section"] not in preferred)
    return promoted + remaining + [h for h in fused if h["payload"]["code"] not in codes]


class CrossEncoder:
    """Lazy CPU wrapper around the required BAAI cross-encoder."""

    model_name = RERANKER_MODEL

    def __init__(self, model_name: str = RERANKER_MODEL):
        os.environ.setdefault("HF_HOME", str(CACHE / "huggingface"))
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        # MLX may already have imported the Hub before HF_HOME was configured.
        cache_dir = os.getenv("HF_HUB_CACHE", os.path.join(os.environ["HF_HOME"], "hub"))
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_name, cache_dir=cache_dir
        )
        self.model.eval()
        self.model.to("cpu")
        self.model_name = model_name
        threads = int(os.getenv("RERANKER_THREADS", min(os.cpu_count() or 1, 4)))
        torch.set_num_threads(max(1, threads))

    def score(self, query: str, points: list[dict]) -> list[float]:
        pairs = [(query, input_text(point)) for point in points]
        inputs = self.tokenizer(
            pairs, padding=True, truncation=True, max_length=512, return_tensors="pt"
        )
        with self.torch.inference_mode():
            logits = self.model(**inputs).logits.reshape(-1)
        return [float(value) for value in logits]


def rerank(query: str, candidates: list[dict], model, *, limit: int = RESULT_LIMIT):
    if not 1 <= limit <= RESULT_LIMIT:
        raise ValueError(f"limit must be between 1 and {RESULT_LIMIT}")
    if not candidates:
        return []
    scores = model.score(query, candidates)
    if len(scores) != len(candidates):
        raise ValueError("Reranker returned a score for a different number of passages")
    ranked = [{**hit, "rerank_score": score} for hit, score in zip(candidates, scores, strict=True)]
    ranked.sort(key=lambda hit: (-hit["rerank_score"], -hit["rrf_score"], hit["id"]))
    return ranked[:limit]


async def hybrid_search(
    http,
    vector: list[float],
    query: str,
    bm25: BM25,
    *,
    name: str = ALIAS,
    category: str | None = None,
    code: str | None = None,
    candidates: int = CANDIDATE_LIMIT,
    limit: int = RESULT_LIMIT,
    reranker=None,
    section_aware=False,
):
    """Run dense and BM25 retrieval concurrently, then fuse and optionally rerank."""
    if not 1 <= limit <= RESULT_LIMIT or not limit <= candidates <= CANDIDATE_LIMIT:
        raise ValueError("limit must be 1..5 and candidates must be limit..20")
    if section_aware and reranker:
        raise ValueError("Select either section ranking or the cross-encoder")
    dense, lexical = await asyncio.gather(
        search(http, vector, name=name, category=category, code=code, limit=candidates),
        asyncio.to_thread(bm25.search, query, category=category, code=code, limit=candidates),
    )
    fused = rrf(dense, lexical, limit=candidates)
    if section_aware:
        final = section_rank(query, fused)[:limit]
    elif reranker:
        final = await asyncio.to_thread(rerank, query, fused, reranker, limit=limit)
    else:
        final = fused[:limit]
    return {"dense": dense, "bm25": lexical, "rrf": fused, "reranked": final}
