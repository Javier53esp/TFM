def _create_opportunity(client, name="Licitación de prueba"):
    r = client.post("/opportunities", json={"name": name, "client": "Cliente SA"})
    assert r.status_code == 201
    return r.json()["id"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_list_opportunities(client):
    opp_id = _create_opportunity(client)
    r = client.get("/opportunities")
    assert [o["id"] for o in r.json()] == [opp_id]
    assert client.get(f"/opportunities/{opp_id}").json()["client"] == "Cliente SA"


def test_empty_name_is_rejected(client):
    assert client.post("/opportunities", json={"name": ""}).status_code == 422


def test_unknown_opportunity_is_404(client):
    assert client.get("/opportunities/999").status_code == 404
    files = {"file": ("a.pdf", b"%PDF-1.4", "application/pdf")}
    assert client.post("/opportunities/999/documents", files=files).status_code == 404


def test_upload_pdf_extracts_text(client, pdf_bytes):
    opp_id = _create_opportunity(client)
    files = {"file": ("pliego.pdf", pdf_bytes("Requisito: certificacion ISO 27001"), "application/pdf")}
    r = client.post(f"/opportunities/{opp_id}/documents", files=files)
    assert r.status_code == 201
    body = r.json()
    assert body["page_count"] == 1
    assert "ISO 27001" in body["text"]

    listed = client.get(f"/opportunities/{opp_id}/documents").json()
    assert [d["filename"] for d in listed] == ["pliego.pdf"]
    assert "text" not in listed[0]
    assert "ISO 27001" in client.get(f"/documents/{body['id']}").json()["text"]


def test_scanned_pdf_returns_empty_text(client, pdf_bytes):
    opp_id = _create_opportunity(client)
    files = {"file": ("escaneado.pdf", pdf_bytes(None), "application/pdf")}
    r = client.post(f"/opportunities/{opp_id}/documents", files=files)
    assert r.status_code == 201
    assert r.json()["text"] == ""


def test_non_pdf_is_rejected(client):
    opp_id = _create_opportunity(client)
    files = {"file": ("nota.pdf", b"esto no es un pdf", "application/pdf")}
    assert client.post(f"/opportunities/{opp_id}/documents", files=files).status_code == 422


def test_corrupt_pdf_is_rejected(client):
    opp_id = _create_opportunity(client)
    files = {"file": ("roto.pdf", b"%PDF-1.4 basura", "application/pdf")}
    assert client.post(f"/opportunities/{opp_id}/documents", files=files).status_code == 422


def test_too_large_is_rejected(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "max_upload_mb", 0)
    opp_id = _create_opportunity(client)
    files = {"file": ("a.pdf", b"%PDF-1.4 x", "application/pdf")}
    assert client.post(f"/opportunities/{opp_id}/documents", files=files).status_code == 413


def test_filename_cannot_escape_upload_dir(client, pdf_bytes, tmp_path):
    opp_id = _create_opportunity(client)
    files = {"file": ("../../evil.pdf", pdf_bytes("hola"), "application/pdf")}
    assert client.post(f"/opportunities/{opp_id}/documents", files=files).status_code == 201
    assert not (tmp_path / "evil.pdf").exists()
    assert len(list((tmp_path / "uploads").iterdir())) == 1


def test_database_url_encodes_special_characters_in_password():
    from app.config import Settings

    url = Settings(postgres_user="tfm", postgres_password="p@ss:w/rd#1", database_url=None, _env_file=None).sqlalchemy_url
    assert url == "postgresql+psycopg://tfm:p%40ss%3Aw%2Frd%231@localhost:5432/tfm"
