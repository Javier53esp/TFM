import pytest

from app.ai.embeddings import chunk_text

ISO = (
    "Certificaciones. La empresa dispone de la certificación ISO 27001 en vigor "
    "y cumple el Esquema Nacional de Seguridad en categoría media."
)
DOCUMENTAL = (
    "Gestión documental. Hemos implantado plataformas de archivo digital en dos "
    "ayuntamientos, con migración de más de 50.000 documentos."
)
PAELLA = "Cocina. La receta de la paella valenciana lleva arroz, pollo y garrofón."


def _upload(c, name, text, category="otro", title=None):
    data = {"category": category}
    if title:
        data["title"] = title
    return c.post(
        "/knowledge/documents",
        files={"file": (name, text.encode("utf-8"), "text/markdown")},
        data=data,
    )


# ---- troceado --------------------------------------------------------------


def test_chunking_respects_paragraphs_and_size():
    text = "\n\n".join(f"Párrafo {i}. " + "palabra " * 30 for i in range(6))
    chunks = chunk_text(text, target=450, max_len=600)
    assert len(chunks) > 1
    assert all(len(c) <= 600 for c in chunks)
    assert "Párrafo 0" in chunks[0] and "Párrafo 5" in chunks[-1]


def test_chunking_splits_huge_paragraph_by_sentences_and_words():
    sentences = ". ".join(f"Frase número {i} con algo de texto" for i in range(60)) + "."
    chunks = chunk_text(sentences)
    assert all(len(c) <= 600 for c in chunks)
    one_word_soup = "x" * 2000
    assert all(len(c) <= 600 for c in chunk_text(one_word_soup))


def test_chunking_empty_text():
    assert chunk_text("  \n\n ") == []


# ---- API (SQLite + embeddings falsos) --------------------------------------


def test_upload_list_and_delete(client):
    r = _upload(client, "cert.md", ISO, category="certificacion", title="Certificaciones")
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Certificaciones"
    assert body["category"] == "certificacion"
    assert body["chunk_count"] == 1

    assert [d["id"] for d in client.get("/knowledge/documents").json()] == [body["id"]]
    assert client.delete(f"/knowledge/documents/{body['id']}").status_code == 204
    assert client.get("/knowledge/documents").json() == []
    assert client.delete(f"/knowledge/documents/{body['id']}").status_code == 404


def test_title_defaults_to_filename(client):
    assert _upload(client, "servicios.md", DOCUMENTAL).json()["title"] == "servicios.md"


def test_invalid_category_is_rejected(client):
    assert _upload(client, "a.md", ISO, category="inventada").status_code == 422


def test_upload_pdf(client, pdf_bytes):
    files = {"file": ("ref.pdf", pdf_bytes(DOCUMENTAL), "application/pdf")}
    r = client.post("/knowledge/documents", files=files, data={"category": "referencia"})
    assert r.status_code == 201
    assert r.json()["chunk_count"] == 1


def test_bad_uploads_are_rejected(client, pdf_bytes):
    files = {"file": ("raro.bin", b"\x00\x01 no es pdf", "application/octet-stream")}
    assert client.post("/knowledge/documents", files=files).status_code == 422
    files = {"file": ("vacio.md", b"   \n ", "text/markdown")}
    assert client.post("/knowledge/documents", files=files).status_code == 422
    files = {"file": ("latin1.txt", "canción".encode("latin-1"), "text/plain")}
    assert client.post("/knowledge/documents", files=files).status_code == 422
    files = {"file": ("escaneado.pdf", pdf_bytes(None), "application/pdf")}
    assert client.post("/knowledge/documents", files=files).status_code == 422


def test_search_ranks_the_relevant_document_first(client):
    _upload(client, "cert.md", ISO, "certificacion", "Certificaciones")
    _upload(client, "doc.md", DOCUMENTAL, "referencia", "Referencias")
    _upload(client, "cocina.md", PAELLA, "otro", "Cocina")

    hits = client.get("/knowledge/search", params={"q": "certificación ISO 27001 seguridad"}).json()
    assert hits[0]["document_title"] == "Certificaciones"
    assert hits[0]["category"] == "certificacion"
    assert "ISO 27001" in hits[0]["text"]
    assert hits[0]["score"] > hits[-1]["score"]

    hits = client.get("/knowledge/search", params={"q": "migración de documentos en ayuntamientos"}).json()
    assert hits[0]["document_title"] == "Referencias"


def test_search_limit_and_validation(client):
    _upload(client, "a.md", ISO)
    _upload(client, "b.md", DOCUMENTAL)
    assert len(client.get("/knowledge/search", params={"q": "documentos", "limit": 1}).json()) == 1
    assert client.get("/knowledge/search", params={"q": "a"}).status_code == 422
    assert client.get("/knowledge/search", params={"q": "ok", "limit": 99}).status_code == 422


def test_search_with_empty_knowledge_base(client):
    assert client.get("/knowledge/search", params={"q": "lo que sea"}).json() == []


# ---- PostgreSQL + pgvector reales (solo con TEST_DATABASE_URL) -------------


def test_search_on_real_postgres_pgvector(pg_client):
    _upload(pg_client, "cert.md", ISO, "certificacion", "Certificaciones")
    _upload(pg_client, "doc.md", DOCUMENTAL, "referencia", "Referencias")
    _upload(pg_client, "cocina.md", PAELLA, "otro", "Cocina")

    hits = pg_client.get("/knowledge/search", params={"q": "certificación ISO 27001"}).json()
    assert hits[0]["document_title"] == "Certificaciones"
    assert hits[0]["score"] > hits[-1]["score"]
    assert pg_client.delete(f"/knowledge/documents/{hits[0]['document_id']}").status_code == 204
