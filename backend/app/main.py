import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas
from .config import settings
from .database import Base, engine, get_db
from .pdf import PdfError, extract_text


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fase 1: las tablas se crean al arrancar. Más adelante se usarán migraciones.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Plataforma de ofertas comerciales", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/opportunities", response_model=schemas.OpportunityOut, status_code=201)
def create_opportunity(data: schemas.OpportunityCreate, db: Session = Depends(get_db)):
    opp = models.Opportunity(name=data.name.strip(), client=data.client)
    db.add(opp)
    db.commit()
    return opp


@app.get("/opportunities", response_model=list[schemas.OpportunityOut])
def list_opportunities(db: Session = Depends(get_db)):
    return db.scalars(select(models.Opportunity).order_by(models.Opportunity.id)).all()


def _get_opportunity(db: Session, opportunity_id: int) -> models.Opportunity:
    opp = db.get(models.Opportunity, opportunity_id)
    if opp is None:
        raise HTTPException(404, "Oportunidad no encontrada")
    return opp


@app.get("/opportunities/{opportunity_id}", response_model=schemas.OpportunityOut)
def get_opportunity(opportunity_id: int, db: Session = Depends(get_db)):
    return _get_opportunity(db, opportunity_id)


@app.post(
    "/opportunities/{opportunity_id}/documents",
    response_model=schemas.DocumentDetail,
    status_code=201,
)
async def upload_document(
    opportunity_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    _get_opportunity(db, opportunity_id)

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"El archivo supera el máximo de {settings.max_upload_mb} MB")

    try:
        text, page_count = extract_text(data)
    except PdfError as exc:
        raise HTTPException(422, str(exc)) from exc

    # El archivo se guarda con un nombre generado: el nombre del usuario no se usa
    # para construir rutas (evita escrituras fuera de la carpeta de subidas).
    stored_name = f"{uuid.uuid4().hex}.pdf"
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / stored_name).write_bytes(data)

    doc = models.Document(
        opportunity_id=opportunity_id,
        filename=(file.filename or "documento.pdf")[:255],
        stored_name=stored_name,
        size_bytes=len(data),
        page_count=page_count,
        text=text,
    )
    db.add(doc)
    db.commit()
    return doc


@app.get(
    "/opportunities/{opportunity_id}/documents",
    response_model=list[schemas.DocumentOut],
)
def list_documents(opportunity_id: int, db: Session = Depends(get_db)):
    opp = _get_opportunity(db, opportunity_id)
    return opp.documents


@app.get("/documents/{document_id}", response_model=schemas.DocumentDetail)
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    return doc
