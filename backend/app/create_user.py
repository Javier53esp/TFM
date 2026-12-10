"""Crea un usuario desde la terminal: python -m app.create_user correo@ejemplo.com --role admin"""

import argparse
import getpass

from fastapi import HTTPException

from .auth import create_user
from .database import Base, SessionLocal, engine


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("--name", default="")
    parser.add_argument("--role", choices=["admin", "user"], default="user")
    args = parser.parse_args()

    password = getpass.getpass("Contraseña (mínimo 10 caracteres): ")
    if password != getpass.getpass("Repítela: "):
        raise SystemExit("Las contraseñas no coinciden.")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        try:
            user = create_user(db, args.email, args.name, password, args.role)
        except HTTPException as exc:
            raise SystemExit(f"Error: {exc.detail}") from exc
    print(f"Usuario creado: {user.email} ({user.role})")


if __name__ == "__main__":
    main()
