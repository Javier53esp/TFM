from io import BytesIO

import pytest
from docx import Document
from openpyxl import Workbook
from pptx import Presentation

from app.readers import ReadError, read_document


def _docx() -> bytes:
    d = Document()
    d.add_paragraph("Requisito: certificación ISO 27001 vigente")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "Perfil"
    t.rows[0].cells[1].text = "Jefe de proyecto"
    buf = BytesIO()
    d.save(buf)
    return buf.getvalue()


def _xlsx() -> bytes:
    wb = Workbook()
    wb.active.title = "Solvencia"
    wb.active.append(["Año", "Facturación"])
    wb.active.append([2025, 1200000])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _pptx() -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Metodología"
    slide.placeholders[1].text = "Entrega por fases"
    slide.notes_slide.notes_text_frame.text = "Nota interna"
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_docx_incluye_parrafos_y_tablas():
    text, pages, ext = read_document("a.DOCX", _docx())
    assert "ISO 27001" in text and "Perfil | Jefe de proyecto" in text
    assert ext == ".docx" and pages == 0


def test_xlsx_lee_hojas():
    text, pages, ext = read_document("a.xlsx", _xlsx())
    assert "Hoja: Solvencia" in text and "2025 | 1200000" in text
    assert pages == 1 and ext == ".xlsx"


def test_pptx_lee_diapositivas_y_notas():
    text, pages, ext = read_document("a.pptx", _pptx())
    assert "Metodología" in text and "Entrega por fases" in text and "Nota interna" in text
    assert pages == 1 and ext == ".pptx"


@pytest.mark.parametrize("name", ["a.pages", "a.numbers", "a.key", "a.doc", "a.xls", "a.ppt"])
def test_formatos_no_soportados_dan_pista(name):
    with pytest.raises(ReadError, match="Formato no admitido"):
        read_document(name, b"x")


def test_extension_desconocida_y_zip_falso():
    with pytest.raises(ReadError):
        read_document("a.zip", b"PK")
    with pytest.raises(ReadError, match="no es un Word"):
        read_document("a.docx", b"no soy un zip")


def test_subida_office_por_api(client):
    opp = client.post("/opportunities", json={"name": "X"}).json()
    r = client.post(
        f"/opportunities/{opp['id']}/documents",
        files={"file": ("pliego.docx", _docx(), "application/octet-stream")},
    )
    assert r.status_code == 201
    assert "ISO 27001" in r.json()["text"] and r.json()["filename"] == "pliego.docx"
    bad = client.post(
        f"/opportunities/{opp['id']}/documents",
        files={"file": ("a.pages", b"x", "application/octet-stream")},
    )
    assert bad.status_code == 422 and "Pages" in bad.json()["detail"]


def test_conocimiento_acepta_xlsx(client):
    r = client.post(
        "/knowledge/documents",
        files={"file": ("solvencia.xlsx", _xlsx(), "application/octet-stream")},
        data={"category": "otro"},
    )
    assert r.status_code == 201 and r.json()["chunk_count"] >= 1
