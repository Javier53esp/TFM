"""Exportación del contraste a Excel (un requisito por fila)."""

from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from . import models
from .database import get_db

router = APIRouter(tags=["exportación"])

STATUS_LABEL = {"cumple": "Cumple", "parcial": "Parcial", "brecha": "Brecha"}
REVIEW_LABEL = {"pending": "Pendiente", "accepted": "Aceptado", "rejected": "Rechazado"}
FILL = {
    "Cumple": "D1FAE5",
    "Parcial": "FEF3C7",
    "Brecha": "FEE2E2",
}
HEADERS = [
    ("Código", 10), ("Categoría", 20), ("Obligatorio", 12), ("Requisito", 60),
    ("Estado", 14), ("Justificación", 70), ("Evidencias (documentos)", 40),
    ("Revisión", 12), ("Estado corregido por una persona", 18), ("Cita literal del pliego", 70),
    ("Riesgo", 10), ("Acción recomendada (IA)", 60), ("Borrador de texto para la oferta (IA)", 70),
]


def build_workbook(doc: models.Document) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Contraste"
    ws.append([h for h, _ in HEADERS])
    for i, (_, width) in enumerate(HEADERS, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="111827")
    ws.freeze_panes = "A2"

    for req in doc.requirements:
        a = req.assessment
        if req.category == "informativo":
            estado = "Informativo"
        elif a is not None:
            estado = STATUS_LABEL.get(a.status, a.status)
        else:
            estado = "Sin evaluar"
        docs = sorted({e.get("document_title", "") for e in (a.evidence if a else [])} - {""})
        ws.append([
            req.code or "",
            req.category,
            "Sí" if req.mandatory else "No",
            req.text,
            estado,
            a.justification if a else "",
            "; ".join(docs),
            REVIEW_LABEL.get(req.review_status, req.review_status),
            "Sí" if a and a.human_modified else "",
            req.source_quote,
            req.recommendation.risk.capitalize() if req.recommendation else "",
            req.recommendation.action if req.recommendation else "",
            req.recommendation.offer_text if req.recommendation else "",
        ])
        row = ws.max_row
        if estado in FILL:
            ws.cell(row=row, column=5).fill = PatternFill("solid", fgColor=FILL[estado])
        for c in ws[row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = ws.dimensions

    if doc.review is not None:
        rv = wb.create_sheet("Revisión global")
        rv.column_dimensions["A"].width = 28
        rv.column_dimensions["B"].width = 110
        rows = [("Resumen (IA)", doc.review.summary)]
        rows += [("Incoherencia detectada", t) for t in doc.review.inconsistencies or []]
        rows += [("Posible diferencial", t) for t in doc.review.differentials or []]
        for label, text in rows:
            rv.append([label, text])
            for c in rv[rv.max_row]:
                c.alignment = Alignment(wrap_text=True, vertical="top")
            rv.cell(row=rv.max_row, column=1).font = Font(bold=True)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


@router.get("/documents/{document_id}/export.xlsx")
def export_assessment(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(models.Document, document_id)
    if doc is None:
        raise HTTPException(404, "Documento no encontrado")
    if not doc.requirements:
        raise HTTPException(409, "El documento no tiene requisitos que exportar.")
    stem = doc.filename.rsplit(".", 1)[0]
    filename = quote(f"contraste_{stem}.xlsx")
    return Response(
        build_workbook(doc),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
