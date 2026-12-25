"""Public chat input and the validated result accepted from the local worker."""

from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.generation import CITATION, ERROR_CODE, sentences


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: (
        Literal["destination", "filtrage", "expediteur", "capacite", "compte", "message"] | None
    ) = None
    code: str | None = Field(default=None, pattern=r"^3[0-9]{4}$")


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: UUID = Field(default_factory=uuid4)
    prompt: str = Field(min_length=1, max_length=2000, examples=["Que signifie le code 30007 ?"])
    top_k: int = Field(default=5, ge=1, le=20, strict=True)
    filters: Filters = Field(default_factory=Filters)


class Citation(BaseModel):
    citation_id: str = Field(pattern=r"^C([1-9]|1[0-9]|20)$")
    passage_id: UUID
    code: str = Field(pattern=r"^3[0-9]{4}$")
    source: str
    title: str
    section: str
    content: str = Field(min_length=1)
    score: float = Field(ge=0, le=1)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answered", "abstained"]
    answer: str = Field(min_length=1)
    citations: list[Citation]
    abstention_reason: str | None
    retrieved: int = Field(ge=0, le=20)
    retrieval_ms: float = Field(ge=0)
    raw_first_token_ms: float | None = Field(ge=0)
    generation_ms: float = Field(ge=0)
    validation_ms: float = Field(ge=0)

    @model_validator(mode="after")
    def verify_binding(self):
        cited = {c.citation_id: c for c in self.citations}
        if self.status == "abstained":
            if cited or not self.abstention_reason or self.answer != ABSTENTION:
                raise ValueError("Invalid abstention")
            return self
        if not cited or len(cited) != len(self.citations) or self.abstention_reason is not None:
            raise ValueError("Invalid citations")
        for marker, citation in cited.items():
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


ABSTENTION = "Je ne peux pas répondre de façon fiable avec les preuves disponibles."
