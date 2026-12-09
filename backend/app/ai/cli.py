"""Prueba rápida sin base de datos ni API web:

    python -m app.ai.cli ../data/demo/pliegos/04_pliego_breve_software_gestion.pdf
"""

import sys
from pathlib import Path

from ..pdf import extract_text
from .extractor import extract_requirements, quote_is_verified


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m app.ai.cli <archivo.pdf>")
    text, pages = extract_text(Path(sys.argv[1]).read_bytes())
    print(f"{pages} páginas, {len(text)} caracteres. Llamando a la IA...\n")
    reqs = extract_requirements(text)
    for r in reqs:
        ok = "cita verificada" if quote_is_verified(r.source_quote, text) else "CITA NO ENCONTRADA"
        obl = "obligatorio" if r.mandatory else "opcional"
        print(f"[{r.code or '-'}] ({r.category}, {obl}, {ok}) {r.text}")
    print(f"\nTotal: {len(reqs)} requisitos")


if __name__ == "__main__":
    main()
