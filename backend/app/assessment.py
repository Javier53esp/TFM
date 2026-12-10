"""Contraste de los requisitos de un documento con el conocimiento corporativo."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas
from .ai.assessor import Evidence, RequirementInput, assess_requirements
from .ai.llm import LLMError, get_llm_client
from .database import get_db
from .ai.embeddings import Embedder
from .knowledge import get_embedder_dep, search_chunks

router = APIRouter(tags=["contraste"])

EVIDENCES_PER_REQUIREMENT = 8


def _get_document(db: Session, document_id: int) -> models.Document:
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    return doc


def _active(doc: models.Document) -> list[models.Requirement]:
    """Requisitos que cuentan: los que una persona no ha rechazado."""
    return [r for r in doc.requirements if r.review_status != "rejected"]


def _evaluable(doc: models.Document) -> list[models.Requirement]:
    """Requisitos que se contrastan: no rechazados y que no son solo datos del contrato."""
    return [r for r in _active(doc) if r.category != "informativo"]


@router.post(
    "/documents/{document_id}/assess-requirements",
    response_model=schemas.AssessmentSummary,
    status_code=201,
)
def assess_document_requirements(
    document_id: int,
    replace: bool = False,
    db: Session = Depends(get_db),
    llm=Depends(get_llm_client),
    embedder: Embedder = Depends(get_embedder_dep),
):
    """Contrasta con IA cada requisito con el conocimiento corporativo. `replace=true` repite."""
    doc = _get_document(db, document_id)
    requirements = _evaluable(doc)
    if not requirements:
        raise HTTPException(409, "El documento no tiene requisitos por contrastar. Extráelos primero.")
    if not db.scalar(select(func.count(models.KnowledgeChunk.id))):
        raise HTTPException(409, "No hay conocimiento corporativo cargado. Sube documentos en /knowledge/documents.")
    if any(r.assessment for r in requirements) and not replace:
        raise HTTPException(409, "Ya hay un contraste. Usa replace=true para repetirlo.")

    vectors = embedder.embed([r.text for r in requirements])
    inputs = []
    for req, vec in zip(requirements, vectors, strict=True):
        hits = search_chunks(db, vec, EVIDENCES_PER_REQUIREMENT)
        inputs.append(
            RequirementInput(
                id=req.id,
                code=req.code,
                text=req.text,
                mandatory=req.mandatory,
                evidences=[
                    Evidence(c.id, c.document_id, c.document.title, c.text, round(score, 4))
                    for c, score in hits
                ],
            )
        )

    try:
        results = assess_requirements(inputs, client=llm)
    except LLMError as exc:
        raise HTTPException(502, str(exc)) from exc

    by_id = {r.id: r for r in requirements}
    for req in requirements:  # solo se borra lo anterior si la IA ha respondido
        req.assessment = None
        req.recommendation = None  # las mejoras propuestas dependían del contraste anterior
    doc.review = None
    db.flush()  # que se borre lo anterior antes de insertar lo nuevo (clave única)
    for res in results:
        by_id[res.requirement_id].assessment = models.RequirementAssessment(
            status=res.status,
            justification=res.justification,
            evidence=[
                {
                    "chunk_id": e.chunk_id,
                    "document_id": e.document_id,
                    "document_title": e.document_title,
                    "text": e.text,
                    "score": e.score,
                }
                for e in res.evidences
            ],
        )
    db.commit()
    return _summary(doc)


def _summary(doc: models.Document) -> schemas.AssessmentSummary:
    active = _evaluable(doc)
    counts = {"cumple": 0, "parcial": 0, "brecha": 0}
    mandatory_gaps = 0
    for req in active:
        if req.assessment:
            counts[req.assessment.status] += 1
            if req.assessment.status == "brecha" and req.mandatory:
                mandatory_gaps += 1
    return schemas.AssessmentSummary(
        total=len(active),
        informativos=sum(1 for r in _active(doc) if r.category == "informativo"),
        sin_evaluar=sum(1 for r in active if r.assessment is None),
        brechas_obligatorias=mandatory_gaps,
        **counts,
    )


@router.get("/documents/{document_id}/assessments", response_model=list[schemas.RequirementWithAssessment])
def list_assessments(document_id: int, db: Session = Depends(get_db)):
    doc = _get_document(db, document_id)
    return [
        schemas.RequirementWithAssessment(requirement=r, assessment=r.assessment)
        for r in _active(doc)
    ]


@router.get("/documents/{document_id}/assessment-summary", response_model=schemas.AssessmentSummary)
def assessment_summary(document_id: int, db: Session = Depends(get_db)):
    return _summary(_get_document(db, document_id))


@router.patch("/assessments/{assessment_id}", response_model=schemas.AssessmentOut)
def update_assessment(assessment_id: int, data: schemas.AssessmentUpdate, db: Session = Depends(get_db)):
    """Revisión humana: corregir el estado o la justificación que dio la IA."""
    assessment = db.get(models.RequirementAssessment, assessment_id)
    if assessment is None:
        raise HTTPException(404, "Contraste no encontrado")
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(assessment, key, value)
    assessment.human_modified = True
    db.commit()
    return assessment
