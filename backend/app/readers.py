"""Lectura de texto de los formatos de documento admitidos.

PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), .txt y .md.
Los formatos de Mac (Pages, Numbers, Keynote) y los antiguos de Office
(.doc, .xls, .ppt) no se pueden leer de forma fiable: se pide exportarlos.
"""

import zipfile
from io import BytesIO

from .pdf import PdfError, extract_text as extract_pdf_text

SUPPORTED = (".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md")
SUPPORTED_LABEL = "PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), .txt o .md"

_UNSUPPORTED_HINTS = {
    ".pages": "Pages: expórtalo desde el Mac a PDF o Word (Archivo > Exportar a).",
    ".numbers": "Numbers: expórtalo desde el Mac a PDF o Excel (Archivo > Exportar a).",
    ".key": "Keynote: expórtalo desde el Mac a PDF o PowerPoint (Archivo > Exportar a).",
    ".doc": "Word antiguo (.doc): guárdalo como .docx o PDF.",
    ".xls": "Excel antiguo (.xls): guárdalo como .xlsx o PDF.",
    ".ppt": "PowerPoint antiguo (.ppt): guárdalo como .pptx o PDF.",
}


class ReadError(Exception):
    """El archivo no se puede leer. El mensaje se muestra al usuario."""


def file_extension(filename: str) -> str:
    name = filename.lower()
    return name[name.rfind("."):] if "." in name else ""


def _open_zip_check(data: bytes, label: str) -> None:
    if not zipfile.is_zipfile(BytesIO(data)):
        raise ReadError(f"El archivo no es un {label} válido.")


def _read_docx(data: bytes) -> tuple[str, int]:
    from docx import Document

    _open_zip_check(data, "Word (.docx)")
    try:
        doc = Document(BytesIO(data))
        parts: list[str] = []
        for block in doc.iter_inner_content():
            if hasattr(block, "rows"):  # tabla
                for row in block.rows:
                    cells = []
                    for cell in row.cells:
                        t = cell.text.strip()
                        if t and (not cells or cells[-1] != t):  # celdas combinadas
                            cells.append(t)
                    if cells:
                        parts.append(" | ".join(cells))
            else:
                t = block.text.strip()
                if t:
                    parts.append(t)
    except ReadError:
        raise
    except Exception as exc:  # noqa: BLE001 - la librería lanza muchos tipos
        raise ReadError("No se ha podido leer el archivo Word.") from exc
    return "\n\n".join(parts), 0  # Word no guarda el número de páginas


def _read_xlsx(data: bytes) -> tuple[str, int]:
    from openpyxl import load_workbook

    _open_zip_check(data, "Excel (.xlsx)")
    try:
        wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
        parts: list[str] = []
        for ws in wb.worksheets:
            rows = []
            for row in ws.iter_rows(values_only=True):
                cells = [str(c).strip() for c in row if c is not None and str(c).strip()]
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                parts.append(f"Hoja: {ws.title}\n" + "\n".join(rows))
        return "\n\n".join(parts), len(wb.worksheets)
    except Exception as exc:  # noqa: BLE001
        raise ReadError("No se ha podido leer el archivo Excel.") from exc


def _shape_texts(shapes) -> list[str]:
    out: list[str] = []
    for shape in shapes:
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            t = shape.text_frame.text.strip()
            if t:
                out.append(t)
        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    out.append(" | ".join(cells))
        if hasattr(shape, "shapes"):  # grupo
            out.extend(_shape_texts(shape.shapes))
    return out


def _read_pptx(data: bytes) -> tuple[str, int]:
    from pptx import Presentation

    _open_zip_check(data, "PowerPoint (.pptx)")
    try:
        prs = Presentation(BytesIO(data))
        parts: list[str] = []
        for i, slide in enumerate(prs.slides, start=1):
            texts = _shape_texts(slide.shapes)
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    texts.append(f"Notas: {notes}")
            if texts:
                parts.append(f"Diapositiva {i}\n" + "\n".join(texts))
        return "\n\n".join(parts), len(prs.slides)
    except Exception as exc:  # noqa: BLE001
        raise ReadError("No se ha podido leer el archivo PowerPoint.") from exc


def _read_plain(data: bytes) -> tuple[str, int]:
    try:
        return data.decode("utf-8"), 1
    except UnicodeDecodeError as exc:
        raise ReadError("El archivo de texto debe estar en UTF-8.") from exc


def read_document(filename: str, data: bytes) -> tuple[str, int, str]:
    """Devuelve (texto, nº de páginas/hojas/diapositivas, extensión).

    El número es 0 cuando el formato no lo guarda (Word). Lanza ReadError.
    """
    ext = file_extension(filename)
    if ext in _UNSUPPORTED_HINTS:
        raise ReadError(f"Formato no admitido. {_UNSUPPORTED_HINTS[ext]}")
    if ext in (".txt", ".md"):
        text, pages = _read_plain(data)
    elif ext == ".docx":
        text, pages = _read_docx(data)
    elif ext == ".xlsx":
        text, pages = _read_xlsx(data)
    elif ext == ".pptx":
        text, pages = _read_pptx(data)
    elif ext == ".pdf" or data.startswith(b"%PDF"):
        ext = ".pdf"
        try:
            text, pages = extract_pdf_text(data)
        except PdfError as exc:
            raise ReadError(str(exc)) from exc
    else:
        raise ReadError(f"Formato no admitido. Se admiten {SUPPORTED_LABEL}.")
    return text, pages, ext
