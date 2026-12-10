import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import auth, models, schemas
from .ai.extractor import ExtractionError, extract_requirements, quote_is_verified
from .ai.llm import get_llm_client
from .ai.schemas import Category
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .assessment import router as assessment_router
from .economics import router as economics_router
from .export import router as export_router
from .history import router as history_router
from .improvement import router as improvement_router
from .knowledge import router as knowledge_router
from .readers import ReadError, read_document


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fase 1: las tablas se crean al arrancar. Más adelante se usarán migraciones.
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        auth.bootstrap_admin(db)
    yield


app = FastAPI(title="Plataforma de ofertas comerciales", version="0.1.0", lifespan=lifespan)


# Todo requiere sesión salvo /health y /auth/login.
protected = [Depends(auth.get_current_user)]
app.include_router(auth.router)
app.include_router(knowledge_router, dependencies=protected)
app.include_router(assessment_router, dependencies=protected)
app.include_router(export_router, dependencies=protected)
app.include_router(improvement_router, dependencies=protected)
app.include_router(history_router, dependencies=protected)
app.include_router(economics_router, dependencies=protected)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/opportunities", dependencies=protected, response_model=schemas.OpportunityOut, status_code=201)
def create_opportunity(data: schemas.OpportunityCreate, db: Session = Depends(get_db)):
    opp = models.Opportunity(name=data.name.strip(), client=data.client)
    db.add(opp)
    db.commit()
    return opp


@app.get("/opportunities", dependencies=protected, response_model=list[schemas.OpportunityOut])
def list_opportunities(db: Session = Depends(get_db)):
    return db.scalars(select(models.Opportunity).order_by(models.Opportunity.id)).all()


def _get_opportunity(db: Session, opportunity_id: int) -> models.Opportunity:
    opp = db.get(models.Opportunity, opportunity_id)
    if opp is None:
        raise HTTPException(404, "Oportunidad no encontrada")
    return opp


@app.get("/opportunities/{opportunity_id}", dependencies=protected, response_model=schemas.OpportunityOut)
def get_opportunity(opportunity_id: int, db: Session = Depends(get_db)):
    return _get_opportunity(db, opportunity_id)


@app.post(
    "/opportunities/{opportunity_id}/documents",
    dependencies=protected,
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

    filename = (file.filename or "documento.pdf")[:255]
    try:
        text, page_count, ext = read_document(filename, data)
    except ReadError as exc:
        raise HTTPException(422, str(exc)) from exc

    # El archivo se guarda con un nombre generado: el nombre del usuario no se usa
    # para construir rutas (evita escrituras fuera de la carpeta de subidas).
    stored_name = f"{uuid.uuid4().hex}{ext}"
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / stored_name).write_bytes(data)

    doc = models.Document(
        opportunity_id=opportunity_id,
        filename=filename,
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
    dependencies=protected,
    response_model=list[schemas.DocumentOut],
)
def list_documents(opportunity_id: int, db: Session = Depends(get_db)):
    opp = _get_opportunity(db, opportunity_id)
    return opp.documents


@app.get("/documents/{document_id}", dependencies=protected, response_model=schemas.DocumentDetail)
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    return doc


@app.post(
    "/documents/{document_id}/extract-requirements",
    dependencies=protected,
    response_model=list[schemas.RequirementOut],
    status_code=201,
)
def extract_document_requirements(
    document_id: int,
    replace: bool = False,
    db: Session = Depends(get_db),
    llm=Depends(get_llm_client),
):
    """Extrae con IA los requisitos del documento. Con ?replace=true sustituye los anteriores."""
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    if doc.requirements and not replace:
        raise HTTPException(
            409, "El documento ya tiene requisitos. Usa replace=true para volver a extraerlos."
        )

    try:
        extracted = extract_requirements(doc.text, client=llm)
    except ExtractionError as exc:
        raise HTTPException(502, str(exc)) from exc

    doc.requirements.clear()
    doc.review = None
    for item in extracted:
        doc.requirements.append(
            models.Requirement(
                code=(item.code or None),
                text=item.text,
                category=item.category,
                mandatory=item.mandatory,
                source_quote=item.source_quote,
                quote_verified=quote_is_verified(item.source_quote, doc.text),
            )
        )
    db.commit()
    return doc.requirements


@app.get("/documents/{document_id}/requirements", dependencies=protected, response_model=list[schemas.RequirementOut])
def list_requirements(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    return doc.requirements


@app.patch("/requirements/{requirement_id}", dependencies=protected, response_model=schemas.RequirementOut)
def update_requirement(
    requirement_id: int, data: schemas.RequirementUpdate, db: Session = Depends(get_db)
):
    """Revisión humana: aceptar, rechazar o corregir un requisito."""
    req = db.get(models.Requirement, requirement_id)
    if req is None:
        raise HTTPException(404, "Requisito no encontrado")
    changes = data.model_dump(exclude_unset=True)
    if "category" in changes and changes["category"] not in Category.__args__:
        raise HTTPException(422, f"Categoría no válida. Opciones: {', '.join(Category.__args__)}")
    for key, value in changes.items():
        if value is not None:
            setattr(req, key, value)
    db.commit()
    return req
