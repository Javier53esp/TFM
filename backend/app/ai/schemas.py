from typing import Literal

from pydantic import BaseModel

Category = Literal[
    "tecnico",
    "economico",
    "administrativo",
    "equipo",
    "entregable",
    "plazo",
    "informativo",
    "criterio_valoracion",
    "otro",
]


class ExtractedRequirement(BaseModel):
    """Un requisito tal y como lo devuelve el modelo."""

    code: str | None
    text: str
    category: Category
    mandatory: bool
    source_quote: str


class ExtractionResult(BaseModel):
    requirements: list[ExtractedRequirement]
