"""Usuarios, inicio de sesión (JWT) y roles.

- Las contraseñas se guardan con argon2 (nunca en claro).
- El token solo lleva el id del usuario: el rol y si está activo se leen de la base de datos
  en cada petición, así que desactivar a alguien o cambiarle el rol surte efecto al instante.
- Roles: "admin" (gestiona usuarios y borra conocimiento) y "user" (trabaja con oportunidades).
"""

import logging
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models
from .config import settings
from .database import get_db

log = logging.getLogger("auth")
router = APIRouter(tags=["usuarios"])
bearer = HTTPBearer(auto_error=False)
hasher = PasswordHash.recommended()
# Para tardar lo mismo cuando el usuario no existe (no revelar qué correos están registrados).
_DUMMY_HASH = hasher.hash("contraseña-de-relleno")

Role = Literal["admin", "user"]
MIN_PASSWORD = 10
_PLACEHOLDER_SECRETS = {"", "cambia_este_secreto"}
_secret: str | None = None


def jwt_secret() -> str:
    global _secret
    if _secret is None:
        if settings.jwt_secret in _PLACEHOLDER_SECRETS:
            _secret = secrets.token_urlsafe(48)
            log.warning("JWT_SECRET no definido: se usa uno aleatorio (las sesiones caducan al reiniciar).")
        else:
            _secret = settings.jwt_secret
    return _secret


def normalize_email(email: str) -> str:
    return email.strip().lower()


def check_password_strength(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise HTTPException(422, f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")


def create_user(db: Session, email: str, name: str, password: str, role: Role = "user") -> models.User:
    email = normalize_email(email)
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(422, "El correo no es válido.")
    check_password_strength(password)
    if db.scalar(select(models.User).where(models.User.email == email)):
        raise HTTPException(409, "Ya existe un usuario con ese correo.")
    user = models.User(email=email, name=name.strip() or email, password_hash=hasher.hash(password), role=role)
    db.add(user)
    db.commit()
    return user


def bootstrap_admin(db: Session) -> None:
    """Crea el primer administrador desde ADMIN_EMAIL / ADMIN_PASSWORD si aún no hay usuarios."""
    if db.scalar(select(func.count(models.User.id))):
        return
    if not (settings.admin_email and settings.admin_password):
        log.warning("No hay usuarios. Define ADMIN_EMAIL y ADMIN_PASSWORD en .env y reinicia el backend.")
        return
    create_user(db, settings.admin_email, settings.admin_name, settings.admin_password, "admin")
    log.warning("Administrador inicial creado: %s", normalize_email(settings.admin_email))


def make_token(user: models.User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.token_hours)
    return jwt.encode({"sub": str(user.id), "exp": exp}, jwt_secret(), algorithm="HS256")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> models.User:
    unauthorized = HTTPException(401, "Sesión no válida o caducada. Inicia sesión de nuevo.", headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise unauthorized
    try:
        payload = jwt.decode(creds.credentials, jwt_secret(), algorithms=["HS256"])
        user = db.get(models.User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized from None
    if user is None or not user.active:
        raise unauthorized
    return user


def require_admin(user: models.User = Depends(get_current_user)) -> models.User:
    if user.role != "admin":
        raise HTTPException(403, "Solo un administrador puede hacer esto.")
    return user


# --- Límite de intentos fallidos de inicio de sesión (en memoria, por correo) ---
MAX_FAILURES = 5
LOCK_SECONDS = 60
_failures: dict[str, tuple[int, float]] = {}


def _locked(email: str) -> bool:
    count, since = _failures.get(email, (0, 0.0))
    if count >= MAX_FAILURES and time.monotonic() - since < LOCK_SECONDS:
        return True
    if count >= MAX_FAILURES:
        _failures.pop(email, None)
    return False


def _register_failure(email: str) -> None:
    count, _ = _failures.get(email, (0, 0.0))
    _failures[email] = (count + 1, time.monotonic())


# --- Esquemas ---
class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    role: str
    active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(BaseModel):
    email: str
    name: str
    password: str
    role: Role = "user"


class UserUpdate(BaseModel):
    name: str | None = None
    role: Role | None = None
    active: bool | None = None
    password: str | None = None


# --- Endpoints ---
@router.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    email = normalize_email(data.email)
    if _locked(email):
        raise HTTPException(429, "Demasiados intentos fallidos. Espera un minuto.")
    user = db.scalar(select(models.User).where(models.User.email == email))
    ok = hasher.verify(data.password, user.password_hash if user else _DUMMY_HASH)
    if not (user and ok and user.active):
        _register_failure(email)
        raise HTTPException(401, "Correo o contraseña incorrectos.")
    _failures.pop(email, None)
    return TokenOut(access_token=make_token(user), user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def me(user: models.User = Depends(get_current_user)):
    return user


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: models.User = Depends(require_admin)):
    return db.scalars(select(models.User).order_by(models.User.id)).all()


@router.post("/users", response_model=UserOut, status_code=201)
def add_user(data: UserCreate, db: Session = Depends(get_db), _: models.User = Depends(require_admin)):
    return create_user(db, data.email, data.name, data.password, data.role)


def _active_admins(db: Session) -> int:
    return db.scalar(select(func.count(models.User.id)).where(models.User.role == "admin", models.User.active.is_(True))) or 0


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(404, "Usuario no encontrado")
    changes = data.model_dump(exclude_unset=True)
    loses_admin = user.role == "admin" and user.active and (
        changes.get("role") == "user" or changes.get("active") is False
    )
    if loses_admin and _active_admins(db) <= 1:
        raise HTTPException(409, "Tiene que quedar al menos un administrador activo.")
    if "password" in changes:
        check_password_strength(changes["password"])
        user.password_hash = hasher.hash(changes["password"])
    for field in ("name", "role", "active"):
        if field in changes and changes[field] is not None:
            setattr(user, field, changes[field])
    db.commit()
    return user
