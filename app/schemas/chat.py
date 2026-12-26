"""Public chat input and the validated result accepted from the local worker."""

from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.catalogue import catalogue, verified_passages
from app.dialogue import Memory, Route, listing, valid_guidance, page_entries
from app.generation import ABSTENTION as ABSTENTION
from app.generation import (
    ABSTENTIONS,
    DEFAULT_LANGUAGE,
    CITATION,
    ERROR_CODE,
    abstention_text,
    sentences,
)


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: (
        Literal["destination", "filtrage", "expediteur", "capacite", "compte", "message"] | None
    ) = None
    code: str | None = Field(default=None, pattern=r"^3[0-9]{4}$")


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: UUID = Field(default_factory=uuid4)
    prompt: str = Field(min_length=1, max_length=2000, examples=["What does error 30007 mean?"])
    top_k: int = Field(default=5, ge=1, le=20, strict=True)
    filters: Filters = Field(default_factory=Filters)


class WorkerRequest(ChatRequest):
    history: list[Memory] = Field(default_factory=list, max_length=6)


class Citation(BaseModel):
    citation_id: str = Field(pattern=r"^C([1-9]|1[0-9]|20)$")
    passage_id: UUID
    code: str = Field(pattern=r"^3[0-9]{4}$")
    source: str
    title: str
    section: str
    content: str = Field(min_length=1)
    score: float | None = Field(ge=0, le=1)


class Ranking(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")
    passage_id: UUID
    dense: float | None
    bm25: float | None
    rrf: float = Field(gt=0)
    logit: float
    rank: int = Field(ge=1, le=20)
    selected: int | None = Field(ge=1, le=20)


class StoredAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answered", "abstained", "guidance", "partial"]
    route: Route | None = None
    notice: str | None = None
    ranking: list[Ranking] = Field(default_factory=list, max_length=20)
    planning_ms: float = Field(default=0, ge=0)
    answer: str = Field(min_length=1)
    citations: list[Citation]
    abstention_reason: str | None
    retrieved: int = Field(ge=0, le=20)
    retrieval_ms: float = Field(ge=0)
    raw_first_token_ms: float | None = Field(ge=0)
    generation_ms: float = Field(ge=0)
    validation_ms: float = Field(ge=0)


class Answer(StoredAnswer):
    @model_validator(mode="after")
    def verify_binding(self):
        if self.ranking:
            from app.services.rag_engine import calibrated_score

            selected = [r for r in self.ranking if r.selected]
            if (
                [r.rank for r in self.ranking] != list(range(1, len(self.ranking) + 1))
                or len(set(r.passage_id for r in self.ranking)) != len(self.ranking)
                or [r.selected for r in selected] != list(range(1, self.retrieved + 1))
            ):
                raise ValueError("Inconsistent ranking")
            by_marker = {f"C{r.selected}": r for r in selected}
            for c in self.citations:
                row = by_marker.get(c.citation_id)
                if (
                    not row
                    or row.passage_id != c.passage_id
                    or calibrated_score(row.logit) != c.score
                ):
                    raise ValueError("Invalid relevance score")
        cited = {c.citation_id: c for c in self.citations}
        route = self.route
        if route and (
            any(code in catalogue() for code in route.missing)
            or (
                route.tool in ("catalogue", "lookup", "diagnose")
                and any(code not in catalogue() for code in route.codes)
            )
        ):
            raise ValueError("Incorrect catalogue membership")
        if self.status == "guidance":
            if (
                not route
                or route.tool not in ("help", "clarify", "unavailable", "outside")
                or self.citations
                or self.abstention_reason
                or self.notice
                or self.retrieved
                or not valid_guidance(route, self.answer)
            ):
                raise ValueError("Invalid service guidance")
            return self
        if self.status == "partial":
            if (
                not route
                or route.tool != "lookup"
                or not route.missing
                or not self.notice
                or not valid_guidance(route, self.notice)
            ):
                raise ValueError("Missing scope notice")
        elif self.notice is not None or (route and route.missing and self.status != "abstained"):
            raise ValueError("Unexpected scope notice")
        if self.status == "abstained":
            if cited or not self.abstention_reason or self.answer not in ABSTENTIONS.values():
                raise ValueError("Invalid abstention")
            return self
        if not cited or len(cited) != len(self.citations) or self.abstention_reason is not None:
            raise ValueError("Invalid citations")
        if route and route.tool in ("catalogue", "lookup"):
            cards = page_entries(route)
            if self.answer != listing(route) or len(cards) != len(cited):
                raise ValueError("Invalid catalogue text")
            for i, (card, c) in enumerate(zip(cards, self.citations, strict=True), 1):
                if (
                    c.citation_id != f"C{i}"
                    or c.code != card["code"]
                    or c.score is not None
                    or str(c.passage_id) != card["passage_id"]
                    or c.content != card["excerpt"]
                    or c.title != card["original_title"]
                    or c.section != "Description"
                ):
                    raise ValueError("Invalid catalogue evidence")
        elif any(c.score is None for c in self.citations) or (route and route.tool != "diagnose"):
            raise ValueError("Invalid diagnostic route")
        if route and route.codes and not set(route.codes) <= {c.code for c in self.citations}:
            raise ValueError("Incomplete diagnostic")
        for marker, citation in cited.items():
            if route and route.tool == "diagnose":
                stored = verified_passages().get(str(citation.passage_id))
                if not stored or any(
                    stored[k] != getattr(citation, k)
                    for k in ("title", "code", "section", "source", "content")
                ):
                    raise ValueError("Unknown diagnostic evidence")
            if (
                int(marker[1:]) > self.retrieved
                or citation.source != f"https://www.twilio.com/docs/api/errors/{citation.code}"
            ):
                raise ValueError("Invalid source")
        used = set()
        for sentence in sentences(self.answer):
            if not sentence.strip():
                continue
            markers = {"C" + m["number"] for m in CITATION.finditer(sentence)}
            if not markers or not markers <= cited.keys():
                raise ValueError("Uncited assertion")
            if set(ERROR_CODE.findall(sentence)) - {cited[m].code for m in markers}:
                raise ValueError("Citation code mismatch")
            used.update(markers)
        if used != cited.keys():
            raise ValueError("Unreferenced source")
        return self


def tool_result(
    route: Route, planning_ms: float, text: str | None = None, *, language: str = DEFAULT_LANGUAGE
) -> Answer:
    if not text and (route.tool not in ("catalogue", "lookup") or route.missing):
        return Answer(
            status="abstained",
            route=route,
            answer=abstention_text(language),
            citations=[],
            abstention_reason="service_validation",
            retrieved=0,
            planning_ms=planning_ms,
            retrieval_ms=0,
            raw_first_token_ms=None,
            generation_ms=0,
            validation_ms=0,
        )
    direct = route.tool in ("catalogue", "lookup")
    citations = (
        [
            Citation(
                citation_id=f"C{i}",
                passage_id=d["passage_id"],
                code=d["code"],
                title=d["original_title"],
                section="Description",
                source=d["source"],
                content=d["excerpt"],
                score=None,
            )
            for i, d in enumerate(page_entries(route), 1)
        ]
        if direct
        else []
    )
    return Answer(
        status=("partial" if route.missing else "answered") if direct else "guidance",
        route=route,
        answer=listing(route) if direct else text or "",
        notice=text if direct and route.missing else None,
        citations=citations,
        abstention_reason=None,
        retrieved=len(citations),
        planning_ms=planning_ms,
        retrieval_ms=0,
        raw_first_token_ms=None,
        generation_ms=0,
        validation_ms=0,
    )
