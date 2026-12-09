from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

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
