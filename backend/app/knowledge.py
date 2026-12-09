"""Conocimiento corporativo: subir documentos, trocearlos y buscar por significado."""

import math
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .ai.embeddings import Embedder, chunk_text, get_embedder
from .config import settings
from .database import get_db
from .pdf import PdfError, extract_text

router = APIRouter(prefix="/knowledge", tags=["conocimiento"])

Category = Literal["metodologia", "servicio", "referencia", "perfil", "certificacion", "otro"]
TEXT_EXTENSIONS = (".txt", ".md")


class KnowledgeDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    filename: str
    size_bytes: int
    chunk_count: int


class SearchHit(BaseModel):
    chunk_id: int
    document_id: int
    document_title: str
    category: str
    position: int
    text: str
    score: float  # similitud coseno: más cerca de 1, más parecido


def get_embedder_dep() -> Embedder:
    """Dependencia del embedder (los tests la sustituyen por uno falso)."""
    return get_embedder()


def _out(doc: models.KnowledgeDocument) -> KnowledgeDocumentOut:
    return KnowledgeDocumentOut(
        id=doc.id,
        title=doc.title,
        category=doc.category,
        filename=doc.filename,
        size_bytes=doc.size_bytes,
        chunk_count=len(doc.chunks),
    )


def _read_text(filename: str, data: bytes) -> str:
    if filename.lower().endswith(TEXT_EXTENSIONS):
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(422, "El archivo de texto debe estar en UTF-8.") from exc
    try:
        text, _pages = extract_text(data)
    except PdfError as exc:
        raise HTTPException(422, f"{exc} Se admiten PDF, .txt y .md.") from exc
    return text


@router.post("/documents", response_model=KnowledgeDocumentOut, status_code=201)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    category: Category = Form("otro"),
    title: str | None = Form(None),
    db: Session = Depends(get_db),
    embedder: Embedder = Depends(get_embedder_dep),
):
    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"El archivo supera el máximo de {settings.max_upload_mb} MB")

    filename = (file.filename or "documento")[:255]
    chunks = chunk_text(_read_text(filename, data))
    if not chunks:
        raise HTTPException(422, "El documento no tiene texto (¿es un PDF escaneado?).")

    vectors = embedder.embed(chunks)
    doc = models.KnowledgeDocument(
        title=(title or filename).strip()[:200],
        category=category,
        filename=filename,
        size_bytes=len(data),
        chunks=[
            models.KnowledgeChunk(position=i, text=text, embedding=vec)
            for i, (text, vec) in enumerate(zip(chunks, vectors, strict=True))
        ],
    )
    db.add(doc)
    db.commit()
    return _out(doc)


@router.get("/documents", response_model=list[KnowledgeDocumentOut])
def list_knowledge_documents(db: Session = Depends(get_db)):
    docs = db.scalars(select(models.KnowledgeDocument).order_by(models.KnowledgeDocument.id)).all()
    return [_out(d) for d in docs]


@router.delete("/documents/{document_id}", status_code=204)
def delete_knowledge_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(models.KnowledgeDocument, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    db.delete(doc)
    db.commit()


def _cosine(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / (na * nb) if na and nb else 0.0


def search_chunks(
    db: Session, query_vec: list[float], limit: int
) -> list[tuple[models.KnowledgeChunk, float]]:
    """Los `limit` fragmentos más parecidos al vector, con su similitud coseno."""
    chunk = models.KnowledgeChunk

    if db.get_bind().dialect.name == "postgresql":
        distance = chunk.embedding.cosine_distance(query_vec)
        rows = db.execute(select(chunk, distance).order_by(distance).limit(limit)).all()
        return [(c, 1.0 - float(d)) for c, d in rows]

    # SQLite (tests): se calcula en Python
    everything = db.scalars(select(chunk)).all()
    scored = [(c, _cosine(query_vec, list(c.embedding))) for c in everything]
    return sorted(scored, key=lambda pair: pair[1], reverse=True)[:limit]


@router.get("/search", response_model=list[SearchHit])
def search_knowledge(
    q: str = Query(min_length=2, max_length=500),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    embedder: Embedder = Depends(get_embedder_dep),
):
    """Búsqueda semántica: devuelve los fragmentos más parecidos a la pregunta, con su fuente."""
    query_vec = embedder.embed([q])[0]
    return [
        SearchHit(
            chunk_id=c.id,
            document_id=c.document_id,
            document_title=c.document.title,
            category=c.document.category,
            position=c.position,
            text=c.text,
            score=round(score, 4),
        )
        for c, score in search_chunks(db, query_vec, limit)
    ]
