from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PdfError(Exception):
    """El archivo no es un PDF legible."""


def extract_text(data: bytes) -> tuple[str, int]:
    """Devuelve (texto, nº de páginas). Lanza PdfError si no se puede leer.

    Los PDF escaneados (solo imagen) devuelven texto vacío: requieren OCR,
    que queda fuera de esta fase.
    """
    if not data.startswith(b"%PDF"):
        raise PdfError("El archivo no es un PDF.")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise PdfError("El PDF está protegido con contraseña.")
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
    except PdfError:
        raise
    except (PdfReadError, ValueError, KeyError, OSError) as exc:
        raise PdfError("No se ha podido leer el PDF.") from exc
    return "\n\n".join(p for p in pages if p), len(pages)
