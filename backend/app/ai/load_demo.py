"""Carga el corpus ficticio de data/demo/empresa en la API que esté en marcha:

    python -m app.ai.load_demo            # contra http://localhost:8000
    python -m app.ai.load_demo http://otra-url:8000
"""

import json
import sys
import urllib.request
import uuid
from pathlib import Path

from ..config import ROOT_DIR

CATEGORIES = {
    "01_metodologia": "metodologia",
    "02_servicios": "servicio",
    "03_referencias": "referencia",
    "04_perfiles": "perfil",
    "05_certificaciones": "certificacion",
}


def _post_file(url: str, path: Path, category: str) -> dict:
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="category"\r\n\r\n{category}\r\n'.encode(),
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            "Content-Type: text/markdown\r\n\r\n"
        ).encode()
        + path.read_bytes()
        + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    request = urllib.request.Request(
        url, data=b"".join(parts), headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def main() -> None:
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
    folder = ROOT_DIR / "data" / "demo" / "empresa"
    for path in sorted(folder.glob("0*.md")):
        doc = _post_file(f"{base}/knowledge/documents", path, CATEGORIES.get(path.stem, "otro"))
        print(f"{path.name}: {doc['chunk_count']} fragmentos")


if __name__ == "__main__":
    main()
