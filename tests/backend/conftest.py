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
