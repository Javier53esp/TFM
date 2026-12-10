from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .ai.embeddings import EMBEDDING_DIM
from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Opportunity(Base):
    """Oportunidad comercial (una licitación o solicitud de un cliente)."""

    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    client: Mapped[str | None] = mapped_column(String(200), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    documents: Mapped[list["Document"]] = relationship(
        back_populates="opportunity", cascade="all, delete-orphan"
    )
    result: Mapped["OfferResult | None"] = relationship(
        cascade="all, delete-orphan", uselist=False
    )
    economics: Mapped["EconomicAnalysis | None"] = relationship(
        cascade="all, delete-orphan", uselist=False
    )


class Document(Base):
    """Documento subido a una oportunidad (por ahora, pliegos en PDF)."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"))
    filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    opportunity: Mapped[Opportunity] = relationship(back_populates="documents")
    requirements: Mapped[list["Requirement"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="Requirement.id",
    )
    review: Mapped["OfferReview | None"] = relationship(
        back_populates="document", cascade="all, delete-orphan", uselist=False
    )


class Requirement(Base):
    """Requisito extraído de un documento con IA, pendiente de revisión humana."""

    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    code: Mapped[str | None] = mapped_column(String(50), default=None)
    text: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(30))
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    source_quote: Mapped[str] = mapped_column(Text, default="")
    # False si la cita que devolvió la IA no aparece literalmente en el documento.
    quote_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    # pending (por revisar), accepted o rejected: la decisión final es de una persona.
    review_status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    document: Mapped[Document] = relationship(back_populates="requirements")
    assessment: Mapped["RequirementAssessment | None"] = relationship(
        back_populates="requirement", cascade="all, delete-orphan", uselist=False
    )
    recommendation: Mapped["RequirementRecommendation | None"] = relationship(
        back_populates="requirement", cascade="all, delete-orphan", uselist=False
    )


class KnowledgeDocument(Base):
    """Documento del conocimiento corporativo (metodologías, servicios, referencias...)."""

    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(30))
    filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="KnowledgeChunk.position",
    )


class KnowledgeChunk(Base):
    """Fragmento de un documento con su vector, para la búsqueda semántica."""

    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id"))
    position: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    # pgvector en PostgreSQL; JSON solo en SQLite (tests).
    embedding = mapped_column(Vector(EMBEDDING_DIM).with_variant(JSON(), "sqlite"))

    document: Mapped[KnowledgeDocument] = relationship(back_populates="chunks")


class RequirementAssessment(Base):
    """Contraste de un requisito con el conocimiento corporativo (cumple, parcial o brecha)."""

    __tablename__ = "requirement_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"), unique=True)
    status: Mapped[str] = mapped_column(String(20))  # cumple | parcial | brecha
    justification: Mapped[str] = mapped_column(Text, default="")
    # Copia de los fragmentos usados como evidencia (sigue ahí aunque se borre el documento).
    evidence = mapped_column(JSON, default=list)
    # True si una persona ha corregido el resultado de la IA.
    human_modified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    requirement: Mapped[Requirement] = relationship(back_populates="assessment")


class RequirementRecommendation(Base):
    """Propuesta de mejora de la IA para un requisito en brecha o parcial (siempre revisable)."""

    __tablename__ = "requirement_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"), unique=True)
    kind: Mapped[str] = mapped_column(String(30))
    risk: Mapped[str] = mapped_column(String(10))  # alto | medio | bajo
    action: Mapped[str] = mapped_column(Text, default="")
    offer_text: Mapped[str] = mapped_column(Text, default="")
    human_modified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    requirement: Mapped[Requirement] = relationship(back_populates="recommendation")


class OfferReview(Base):
    """Visión global de la oferta: resumen, incoherencias y posibles elementos diferenciales."""

    __tablename__ = "offer_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), unique=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    inconsistencies = mapped_column(JSON, default=list)
    differentials = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    document: Mapped[Document] = relationship(back_populates="review")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")  # admin | user
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class OfferResult(Base):
    """Estado y resultado de la oferta de una oportunidad (alimenta el histórico por cliente)."""

    __tablename__ = "offer_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), unique=True)
    # en_preparacion | presentada | ganada | perdida | descartada
    status: Mapped[str] = mapped_column(String(20), default="en_preparacion")
    amount: Mapped[float | None] = mapped_column(Float, default=None)  # importe ofertado
    notes: Mapped[str] = mapped_column(Text, default="")  # motivo, lecciones aprendidas
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class EconomicAnalysis(Base):
    """Datos económicos introducidos por una persona. Los resultados se calculan en el código."""

    __tablename__ = "economic_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), unique=True)
    price: Mapped[float | None] = mapped_column(Float, default=None)  # precio de la oferta
    contingency_pct: Mapped[float] = mapped_column(Float, default=0.0)
    target_margin_pct: Mapped[float] = mapped_column(Float, default=15.0)
    min_margin_pct: Mapped[float] = mapped_column(Float, default=5.0)
    lines = mapped_column(JSON, default=list)  # [{concept, category, amount}]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
