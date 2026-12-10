from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OpportunityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    client: str | None = Field(default=None, max_length=200)


class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    client: str | None
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    opportunity_id: int
    filename: str
    size_bytes: int
    page_count: int
    created_at: datetime


class DocumentDetail(DocumentOut):
    text: str


class RequirementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    code: str | None
    text: str
    category: str
    mandatory: bool
    source_quote: str
    quote_verified: bool
    review_status: str


class RequirementUpdate(BaseModel):
    """Corrección humana de un requisito: todos los campos son opcionales."""

    text: str | None = Field(default=None, min_length=1)
    category: str | None = None
    mandatory: bool | None = None
    review_status: Literal["pending", "accepted", "rejected"] | None = None


class EvidenceOut(BaseModel):
    chunk_id: int
    document_id: int
    document_title: str
    text: str
    score: float


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    justification: str
    evidence: list[EvidenceOut]
    human_modified: bool


class AssessmentUpdate(BaseModel):
    """Corrección humana del contraste."""

    status: Literal["cumple", "parcial", "brecha"] | None = None
    justification: str | None = None


class RequirementWithAssessment(BaseModel):
    requirement: RequirementOut
    assessment: AssessmentOut | None


class AssessmentSummary(BaseModel):
    total: int  # requisitos no rechazados
    cumple: int
    parcial: int
    brecha: int
    sin_evaluar: int
    brechas_obligatorias: int  # requisitos obligatorios en brecha
    informativos: int = 0  # datos del contrato que no se contrastan
