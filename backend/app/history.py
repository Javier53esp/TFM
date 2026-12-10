"""Histórico de ofertas por cliente: estado y resultado de cada oferta, y consulta de las anteriores."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models
from .database import get_db

router = APIRouter(tags=["histórico"])

Status = Literal["en_preparacion", "presentada", "ganada", "perdida", "descartada"]


class ResultIn(BaseModel):
    status: Status
    amount: float | None = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=5000)


class ResultOut(ResultIn):
    pass


class HistoryItem(BaseModel):
    opportunity_id: int
    name: str
    created_at: str
    status: Status
    amount: float | None
    notes: str
    documents: list[str]
    reusable_texts: int  # borradores de oferta que se pueden consultar


class HistoryStats(BaseModel):
    total: int
    ganadas: int
    perdidas: int
    # ganadas / (ganadas + perdidas), en %. None si aún no hay ninguna decidida.
    success_rate: float | None


class HistoryOut(BaseModel):
    client: str | None
    stats: HistoryStats
    items: list[HistoryItem]


class OfferText(BaseModel):
    document: str
    code: str | None
    requirement: str
    offer_text: str
    human_modified: bool


def _opportunity(db: Session, opportunity_id: int) -> models.Opportunity:
    opp = db.get(models.Opportunity, opportunity_id)
    if opp is None:
        raise HTTPException(404, "Oportunidad no encontrada")
    return opp


def _result_out(opp: models.Opportunity) -> ResultOut:
    r = opp.result
    if r is None:
        return ResultOut(status="en_preparacion", amount=None, notes="")
    return ResultOut(status=r.status, amount=r.amount, notes=r.notes)


def _texts(opp: models.Opportunity) -> list[OfferText]:
    out = []
    for doc in opp.documents:
        for req in doc.requirements:
            rec = req.recommendation
            if rec is not None and rec.offer_text.strip():
                out.append(
                    OfferText(
                        document=doc.filename,
                        code=req.code,
                        requirement=req.text,
                        offer_text=rec.offer_text,
                        human_modified=rec.human_modified,
                    )
                )
    return out


@router.get("/opportunities/{opportunity_id}/result", response_model=ResultOut)
def get_result(opportunity_id: int, db: Session = Depends(get_db)):
    return _result_out(_opportunity(db, opportunity_id))


@router.put("/opportunities/{opportunity_id}/result", response_model=ResultOut)
def put_result(opportunity_id: int, data: ResultIn, db: Session = Depends(get_db)):
    """Una persona registra el estado de la oferta y, al decidirse, su resultado."""
    opp = _opportunity(db, opportunity_id)
    if opp.result is None:
        opp.result = models.OfferResult()
    opp.result.status = data.status
    opp.result.amount = data.amount
    opp.result.notes = data.notes.strip()
    db.commit()
    return _result_out(opp)


@router.get("/opportunities/{opportunity_id}/history", response_model=HistoryOut)
def client_history(opportunity_id: int, db: Session = Depends(get_db)):
    """Otras oportunidades del mismo cliente (mismo nombre sin distinguir mayúsculas) y sus resultados."""
    opp = _opportunity(db, opportunity_id)
    client = (opp.client or "").strip()
    items: list[HistoryItem] = []
    if client:
        others = db.scalars(
            select(models.Opportunity)
            .where(func.lower(func.trim(models.Opportunity.client)) == client.lower())
            .where(models.Opportunity.id != opp.id)
            .order_by(models.Opportunity.id.desc())
        ).all()
        for o in others:
            res = _result_out(o)
            items.append(
                HistoryItem(
                    opportunity_id=o.id,
                    name=o.name,
                    created_at=o.created_at.isoformat(),
                    status=res.status,
                    amount=res.amount,
                    notes=res.notes,
                    documents=[d.filename for d in o.documents],
                    reusable_texts=len(_texts(o)),
                )
            )
    won = sum(1 for i in items if i.status == "ganada")
    lost = sum(1 for i in items if i.status == "perdida")
    rate = round(100 * won / (won + lost), 1) if won + lost else None
    return HistoryOut(
        client=client or None,
        stats=HistoryStats(total=len(items), ganadas=won, perdidas=lost, success_rate=rate),
        items=items,
    )


@router.get("/opportunities/{opportunity_id}/offer-texts", response_model=list[OfferText])
def offer_texts(opportunity_id: int, db: Session = Depends(get_db)):
    """Borradores de texto de una oferta anterior, para consultarlos y reutilizarlos."""
    return _texts(_opportunity(db, opportunity_id))
