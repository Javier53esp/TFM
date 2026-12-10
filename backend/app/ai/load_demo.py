"""Carga los datos ficticios de demostración en la aplicación que esté en marcha.

Sube el corpus de la empresa ficticia (data/demo/empresa) como conocimiento corporativo y
crea una oportunidad de ejemplo con el pliego ficticio. Hay que iniciar sesión (cualquier
usuario vale; para el conocimiento no hace falta ser administrador).

    python -m app.ai.load_demo                              # backend de desarrollo (localhost:8000)
    python -m app.ai.load_demo http://localhost:8080/api    # aplicación en Docker

El correo y la contraseña se piden por teclado, o se leen de las variables de entorno
TFM_EMAIL y TFM_PASSWORD. Se pueden cargar solo los documentos con --sin-oportunidad.
"""

import argparse
import getpass
import json
import os
import urllib.error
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
PLIEGO = "pliego_ficticio_gestion_documental.pdf"
OPPORTUNITY = {"name": "Demo: gestión documental (ficticio)", "client": "Ayuntamiento de Villa Ejemplo"}


def _call(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            detail = json.load(exc).get("detail", "")
        except ValueError:
            detail = ""
        raise SystemExit(f"Error {exc.code} de la API: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"No se puede conectar con la API ({exc.reason}). ¿Está arrancada?") from exc


def login(base: str, email: str, password: str) -> str:
    body = json.dumps({"email": email, "password": password}).encode()
    request = urllib.request.Request(f"{base}/auth/login", data=body, headers={"Content-Type": "application/json"})
    return _call(request)["access_token"]


def _multipart(fields: dict[str, str], path: Path, content_type: str) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name, value in fields.items()
    ]
    parts.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode()
        + path.read_bytes()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _post(url: str, token: str, data: bytes, content_type: str) -> dict:
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": content_type, "Authorization": f"Bearer {token}"}
    )
    return _call(request)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", nargs="?", default="http://localhost:8000")
    parser.add_argument("--sin-oportunidad", action="store_true", help="solo cargar el conocimiento")
    args = parser.parse_args()
    base = args.base.rstrip("/")

    email = os.environ.get("TFM_EMAIL") or input("Correo: ")
    password = os.environ.get("TFM_PASSWORD") or getpass.getpass("Contraseña: ")
    token = login(base, email, password)

    demo = ROOT_DIR / "data" / "demo"
    for path in sorted((demo / "empresa").glob("0*.md")):
        body, ctype = _multipart({"category": CATEGORIES.get(path.stem, "otro")}, path, "text/markdown")
        doc = _post(f"{base}/knowledge/documents", token, body, ctype)
        print(f"Conocimiento: {path.name} ({doc['chunk_count']} fragmentos)")

    if not args.sin_oportunidad:
        opp = _post(f"{base}/opportunities", token, json.dumps(OPPORTUNITY).encode(), "application/json")
        body, ctype = _multipart({}, demo / PLIEGO, "application/pdf")
        _post(f"{base}/opportunities/{opp['id']}/documents", token, body, ctype)
        print(f"Oportunidad creada con el pliego ficticio: «{OPPORTUNITY['name']}»")


if __name__ == "__main__":
    main()
