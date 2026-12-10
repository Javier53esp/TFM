"""Viabilidad económica: la persona introduce costes y precio; el cálculo lo hace el código, no la IA."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from . import models
from .assessment import _summary
from .database import get_db

router = APIRouter(tags=["viabilidad económica"])

Category = Literal["personal", "subcontratacion", "licencias", "infraestructura", "otros"]
# (nombre, factor sobre los costes, factor sobre el precio)
SCENARIOS = [
    ("Base", 1.0, 1.0),
    ("Costes +10 %", 1.10, 1.0),
    ("Costes +20 %", 1.20, 1.0),
    ("Precio −5 %", 1.0, 0.95),
    ("Precio −10 %", 1.0, 0.90),
]


class CostLine(BaseModel):
    concept: str = Field(min_length=1, max_length=200)
    category: Category = "otros"
    amount: float = Field(ge=0)


class EconomicsIn(BaseModel):
    price: float | None = Field(default=None, gt=0)
    contingency_pct: float = Field(default=0, ge=0, le=100)
    target_margin_pct: float = Field(default=15, ge=0, lt=100)
    min_margin_pct: float = Field(default=5, ge=0, lt=100)
    lines: list[CostLine] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def _margins(self):
        if self.min_margin_pct > self.target_margin_pct:
            raise ValueError("El margen mínimo no puede superar al margen objetivo")
        return self


class Scenario(BaseModel):
    name: str
    cost: float
    price: float
    margin: float
    margin_pct: float
    verdict: str


class Results(BaseModel):
    direct_cost: float
    contingency: float
    total_cost: float
    margin: float | None
    margin_pct: float | None
    price_for_target_margin: float | None
    # viable | ajustada | no_viable | sin_precio
    verdict: str
    scenarios: list[Scenario]
    by_category: dict[str, float]


class EconomicsOut(BaseModel):
    inputs: EconomicsIn
    results: Results
    mandatory_gaps: int  # brechas obligatorias del contraste técnico (contexto de riesgo)


def verdict_for(margin_pct: float | None, data: EconomicsIn) -> str:
    if margin_pct is None:
        return "sin_precio"
    if margin_pct >= data.target_margin_pct:
        return "viable"
    if margin_pct >= data.min_margin_pct:
        return "ajustada"
    return "no_viable"


def compute(data: EconomicsIn) -> Results:
    direct = sum(line.amount for line in data.lines)
    total = direct * (1 + data.contingency_pct / 100)

    def margin_of(cost: float, price: float | None) -> tuple[float | None, float | None]:
        if price is None:
            return None, None
        return price - cost, (price - cost) / price * 100

    margin, margin_pct = margin_of(total, data.price)
    scenarios = []
    if data.price is not None:
        for name, cost_f, price_f in SCENARIOS:
            cost, price = total * cost_f, data.price * price_f
            m, mp = margin_of(cost, price)
            scenarios.append(
                Scenario(
                    name=name,
                    cost=round(cost, 2),
                    price=round(price, 2),
                    margin=round(m, 2),
                    margin_pct=round(mp, 1),
                    verdict=verdict_for(mp, data),
                )
            )
    by_category: dict[str, float] = {}
    for line in data.lines:
        by_category[line.category] = round(by_category.get(line.category, 0) + line.amount, 2)
    return Results(
        direct_cost=round(direct, 2),
        contingency=round(total - direct, 2),
        total_cost=round(total, 2),
        margin=None if margin is None else round(margin, 2),
        margin_pct=None if margin_pct is None else round(margin_pct, 1),
        price_for_target_margin=round(total / (1 - data.target_margin_pct / 100), 2),
        verdict=verdict_for(margin_pct, data),
        scenarios=scenarios,
        by_category=by_category,
    )


def _opportunity(db: Session, opportunity_id: int) -> models.Opportunity:
    opp = db.get(models.Opportunity, opportunity_id)
    if opp is None:
        raise HTTPException(404, "Oportunidad no encontrada")
    return opp


def _out(opp: models.Opportunity) -> EconomicsOut:
    e = opp.economics
    inputs = (
        EconomicsIn()
        if e is None
        else EconomicsIn(
            price=e.price,
            contingency_pct=e.contingency_pct,
            target_margin_pct=e.target_margin_pct,
            min_margin_pct=e.min_margin_pct,
            lines=[CostLine(**line) for line in (e.lines or [])],
        )
    )
    gaps = sum(_summary(doc).brechas_obligatorias for doc in opp.documents)
    return EconomicsOut(inputs=inputs, results=compute(inputs), mandatory_gaps=gaps)


@router.get("/opportunities/{opportunity_id}/economics", response_model=EconomicsOut)
def get_economics(opportunity_id: int, db: Session = Depends(get_db)):
    return _out(_opportunity(db, opportunity_id))


@router.put("/opportunities/{opportunity_id}/economics", response_model=EconomicsOut)
def put_economics(opportunity_id: int, data: EconomicsIn, db: Session = Depends(get_db)):
    """Guarda los datos económicos y devuelve el cálculo (se sustituyen los anteriores)."""
    opp = _opportunity(db, opportunity_id)
    if opp.economics is None:
        opp.economics = models.EconomicAnalysis()
    e = opp.economics
    e.price = data.price
    e.contingency_pct = data.contingency_pct
    e.target_margin_pct = data.target_margin_pct
    e.min_margin_pct = data.min_margin_pct
    e.lines = [line.model_dump() for line in data.lines]
    db.commit()
    return _out(opp)
