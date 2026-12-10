"""Propuesta de mejoras de la oferta: acciones por requisito y revisión global."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from . import models
from .ai.improver import GapInput, StatusInput, recommend, review_offer
from .ai.llm import LLMError, get_llm_client
from .database import get_db

router = APIRouter(tags=["mejoras"])
GAP_STATUSES = ("brecha", "parcial")
MAX_EVIDENCES = 3


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    requirement_id: int
    kind: str
    risk: str
    action: str
    offer_text: str
    human_modified: bool


class RecommendationUpdate(BaseModel):
    action: str | None = None
    offer_text: str | None = None


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    summary: str
    inconsistencies: list[str]
    differentials: list[str]


class ImprovementsOut(BaseModel):
    review: ReviewOut | None
    recommendations: list[RecommendationOut]


def _get_document(db: Session, document_id: int) -> models.Document:
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    return doc


def _evaluable(doc: models.Document) -> list[models.Requirement]:
    return [
        r
        for r in doc.requirements
        if r.review_status != "rejected" and r.category != "informativo" and r.assessment is not None
    ]


def _out(doc: models.Document) -> ImprovementsOut:
    recs = [r.recommendation for r in doc.requirements if r.recommendation is not None]
    return ImprovementsOut(review=doc.review, recommendations=recs)


@router.post("/documents/{document_id}/improvements", response_model=ImprovementsOut, status_code=201)
def propose_improvements(
    document_id: int,
    replace: bool = False,
    db: Session = Depends(get_db),
    llm=Depends(get_llm_client),
):
    """Propone mejoras con IA a partir del contraste. `replace=true` repite la propuesta."""
    doc = _get_document(db, document_id)
    evaluated = _evaluable(doc)
    if not evaluated:
        raise HTTPException(409, "Primero hay que contrastar los requisitos con el conocimiento.")
    if (doc.review or any(r.recommendation for r in doc.requirements)) and not replace:
        raise HTTPException(409, "Ya hay una propuesta de mejoras. Usa replace=true para repetirla.")

    gaps = [
        GapInput(
            id=r.id,
            code=r.code,
            text=r.text,
            mandatory=r.mandatory,
            status=r.assessment.status,
            justification=r.assessment.justification,
            evidence_texts=[e.get("text", "") for e in (r.assessment.evidence or [])[:MAX_EVIDENCES]],
        )
        for r in evaluated
        if r.assessment.status in GAP_STATUSES
    ]
    statuses = [
        StatusInput(r.code, r.text, r.mandatory, r.assessment.status, r.assessment.justification)
        for r in evaluated
    ]
    try:
        items = recommend(gaps, client=llm) if gaps else []
        review = review_offer(statuses, client=llm)
    except LLMError as exc:
        raise HTTPException(502, str(exc)) from exc

    # Solo se borra lo anterior si la IA ha respondido.
    for r in doc.requirements:
        r.recommendation = None
    doc.review = None
    db.flush()
    by_id = {r.id: r for r in evaluated}
    for item in items:
        by_id[item.requirement_id].recommendation = models.RequirementRecommendation(
            kind=item.kind, risk=item.risk, action=item.action.strip(), offer_text=item.offer_text.strip()
        )
    doc.review = models.OfferReview(
        summary=review.summary.strip(),
        inconsistencies=[s.strip() for s in review.inconsistencies if s.strip()],
        differentials=[s.strip() for s in review.differentials if s.strip()],
    )
    db.commit()
    return _out(doc)


@router.get("/documents/{document_id}/improvements", response_model=ImprovementsOut)
def get_improvements(document_id: int, db: Session = Depends(get_db)):
    return _out(_get_document(db, document_id))


@router.patch("/recommendations/{recommendation_id}", response_model=RecommendationOut)
def update_recommendation(recommendation_id: int, data: RecommendationUpdate, db: Session = Depends(get_db)):
    """Corrección humana de una propuesta (queda marcada como modificada)."""
    rec = db.get(models.RequirementRecommendation, recommendation_id)
    if rec is None:
        raise HTTPException(404, "Propuesta no encontrada")
    changes = data.model_dump(exclude_unset=True)
    for field in ("action", "offer_text"):
        if changes.get(field) is not None:
            setattr(rec, field, changes[field])
    rec.human_modified = True
    db.commit()
    return rec
