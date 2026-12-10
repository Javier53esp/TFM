import hashlib
import math
import os
import re
import unicodedata
from io import BytesIO

import pytest

# Base de datos temporal: se fija antes de importar la app.
os.environ["DATABASE_URL"] = "sqlite://"


class FakeEmbedder:
    """Embeddings falsos y deterministas (bolsa de palabras con hash): sin modelo ni descargas."""

    def embed(self, texts):
        from app.ai.embeddings import EMBEDDING_DIM

        out = []
        for text in texts:
            plain = unicodedata.normalize("NFD", text.lower())
            plain = "".join(c for c in plain if unicodedata.category(c) != "Mn")
            vec = [0.0] * EMBEDDING_DIM
            for word in re.findall(r"[a-z0-9]+", plain):
                if len(word) < 3:
                    continue
                vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIM] += 1.0
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out


def _make_client(engine, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app import database, knowledge, main
    from app.config import settings

    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    database.Base.metadata.create_all(engine)
    testing_session = database.sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    main.app.dependency_overrides[main.get_db] = override_db
    main.app.dependency_overrides[knowledge.get_db] = override_db
    main.app.dependency_overrides[knowledge.get_embedder_dep] = lambda: FakeEmbedder()
    # Por defecto los tests entran como administrador; los de autenticación lo quitan.
    from app import auth, models

    main.app.dependency_overrides[auth.get_current_user] = lambda: models.User(
        id=0, email="test@example.com", name="Test", role="admin", active=True, password_hash=""
    )
    # Sin "with", el evento de arranque (que usa la base real) no se ejecuta.
    return TestClient(main.app), main


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Cliente de pruebas. Por defecto usa SQLite en memoria (rápido, sin Docker).

    Si se define TEST_DATABASE_URL, TODA la batería de tests corre contra esa PostgreSQL
    con pgvector real (por ejemplo postgresql+psycopg://usuario:clave@localhost:5432/tfm_test).
    Ojo: esa base de datos se vacía en cada test; no uses la de desarrollo.
    """
    from sqlalchemy.pool import StaticPool

    from app import database

    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        engine = database.create_engine(url)
        database.Base.metadata.drop_all(engine)
    else:
        engine = database.create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    test_client, main = _make_client(engine, tmp_path, monkeypatch)
    yield test_client
    main.app.dependency_overrides.clear()
    if url:
        database.Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def pg_client(client):
    """Para los tests que solo tienen sentido con PostgreSQL real."""
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("Define TEST_DATABASE_URL para probar con PostgreSQL real")
    return client


class FakeMessages:
    def __init__(self, result=None, stop_reason="end_turn", error=None):
        self.result, self.stop_reason, self.error, self.calls = result, stop_reason, error, []

    def parse(self, **kwargs):
        from types import SimpleNamespace

        self.calls.append(kwargs)
        if self.error:
            raise self.error
        result = self.result(kwargs) if callable(self.result) else self.result
        return SimpleNamespace(parsed_output=result, stop_reason=self.stop_reason)


class FakeLLM:
    def __init__(self, **kwargs):
        self.messages = FakeMessages(**kwargs)


@pytest.fixture()
def use_llm(client):
    """Sustituye el cliente de IA por uno falso: use_llm(FakeLLM(result=...))."""
    from app import main

    def _use(fake):
        main.app.dependency_overrides[main.get_llm_client] = lambda: fake
        return fake

    yield _use
    main.app.dependency_overrides.pop(main.get_llm_client, None)


def make_pdf(text: str | None) -> bytes:
    from reportlab.pdfgen import canvas

    buf = BytesIO()
    c = canvas.Canvas(buf)
    if text:
        c.drawString(72, 750, text)
    c.save()
    return buf.getvalue()


@pytest.fixture()
def pdf_bytes():
    return make_pdf


@pytest.fixture()
def auth_client(client):
    """Cliente sin sesión: usa la autenticación real."""
    from app import auth, main

    main.app.dependency_overrides.pop(auth.get_current_user, None)
    auth._failures.clear()
    return client
