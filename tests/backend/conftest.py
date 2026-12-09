import os
from io import BytesIO

import pytest

# Base de datos y carpeta de subidas temporales: se fijan antes de importar la app.
os.environ["DATABASE_URL"] = "sqlite://"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.pool import StaticPool

    from app import database, main
    from app.config import settings

    engine = database.create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
    # Sin "with", el evento de arranque (que usa la base real) no se ejecuta.
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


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


class FakeMessages:
    def __init__(self, result=None, stop_reason="end_turn", error=None):
        self.result, self.stop_reason, self.error, self.calls = result, stop_reason, error, []

    def parse(self, **kwargs):
        from types import SimpleNamespace

        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(parsed_output=self.result, stop_reason=self.stop_reason)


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
