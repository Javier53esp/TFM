import anthropic
import httpx
import pytest
from conftest import FakeLLM

from app.ai.extractor import normalize, quote_is_verified
from app.ai.schemas import ExtractedRequirement, ExtractionResult

PLIEGO = "Requisito: la plataforma deberá disponer de la certificación ISO 27001 en vigor."


def _req(**kw):
    base = dict(
        code="RT-05",
        text="Certificación ISO 27001",
        category="tecnico",
        mandatory=True,
        source_quote="deberá disponer de la certificación ISO 27001",
    )
    return ExtractedRequirement(**{**base, **kw})


def _doc(client, pdf_bytes, text=PLIEGO):
    opp = client.post("/opportunities", json={"name": "Prueba"}).json()["id"]
    files = {"file": ("p.pdf", pdf_bytes(text), "application/pdf")}
    return client.post(f"/opportunities/{opp}/documents", files=files).json()["id"]


def test_quote_verification_ignores_case_and_whitespace():
    assert quote_is_verified("DEBERÁ  disponer\nde la certificación", PLIEGO)
    assert not quote_is_verified("texto inventado", PLIEGO)
    assert not quote_is_verified("", PLIEGO)
    assert normalize(" A \n b ") == "a b"


def test_extract_saves_requirements_and_flags_invented_quotes(client, pdf_bytes, use_llm):
    doc_id = _doc(client, pdf_bytes)
    fake = use_llm(
        FakeLLM(result=ExtractionResult(requirements=[_req(), _req(code=None, source_quote="cita inventada")]))
    )
    r = client.post(f"/documents/{doc_id}/extract-requirements")
    assert r.status_code == 201
    body = r.json()
    assert [x["quote_verified"] for x in body] == [True, False]
    assert body[0]["review_status"] == "pending"
    assert body[1]["code"] is None
    # El pliego viaja como datos dentro de etiquetas y se usa el formato estructurado.
    call = fake.messages.calls[0]
    assert "<pliego>" in call["messages"][0]["content"]
    assert call["output_format"] is ExtractionResult
    assert len(client.get(f"/documents/{doc_id}/requirements").json()) == 2


def test_second_extraction_needs_replace(client, pdf_bytes, use_llm):
    doc_id = _doc(client, pdf_bytes)
    use_llm(FakeLLM(result=ExtractionResult(requirements=[_req()])))
    assert client.post(f"/documents/{doc_id}/extract-requirements").status_code == 201
    assert client.post(f"/documents/{doc_id}/extract-requirements").status_code == 409
    r = client.post(f"/documents/{doc_id}/extract-requirements?replace=true")
    assert r.status_code == 201
    assert len(client.get(f"/documents/{doc_id}/requirements").json()) == 1


def test_document_without_text_is_rejected_before_calling_the_api(client, pdf_bytes, use_llm):
    doc_id = _doc(client, pdf_bytes, text=None)
    fake = use_llm(FakeLLM(result=ExtractionResult(requirements=[])))
    r = client.post(f"/documents/{doc_id}/extract-requirements")
    assert r.status_code == 502
    assert "escaneado" in r.json()["detail"]
    assert fake.messages.calls == []


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        (dict(result=None, stop_reason="refusal"), "rechazado"),
        (dict(result=None, stop_reason="max_tokens"), "incompleta"),
        (
            dict(
                error=anthropic.AuthenticationError(
                    "bad key",
                    response=httpx.Response(401, request=httpx.Request("POST", "https://x")),
                    body=None,
                )
            ),
            "clave",
        ),
    ],
)
def test_api_problems_become_clear_errors(client, pdf_bytes, use_llm, kwargs, expected):
    doc_id = _doc(client, pdf_bytes)
    use_llm(FakeLLM(**kwargs))
    r = client.post(f"/documents/{doc_id}/extract-requirements")
    assert r.status_code == 502
    assert expected in r.json()["detail"]


def test_unknown_document_is_404(client, use_llm):
    use_llm(FakeLLM())
    assert client.post("/documents/999/extract-requirements").status_code == 404
    assert client.get("/documents/999/requirements").status_code == 404


def test_human_review_updates_a_requirement(client, pdf_bytes, use_llm):
    doc_id = _doc(client, pdf_bytes)
    use_llm(FakeLLM(result=ExtractionResult(requirements=[_req()])))
    req_id = client.post(f"/documents/{doc_id}/extract-requirements").json()[0]["id"]

    r = client.patch(f"/requirements/{req_id}", json={"review_status": "accepted", "text": "ISO 27001 en vigor"})
    assert r.status_code == 200
    assert r.json()["review_status"] == "accepted"
    assert r.json()["text"] == "ISO 27001 en vigor"
    assert r.json()["source_quote"].startswith("deberá")  # la cita original no se toca

    assert client.patch(f"/requirements/{req_id}", json={"review_status": "otro"}).status_code == 422
    assert client.patch(f"/requirements/{req_id}", json={"category": "inventada"}).status_code == 422
    assert client.patch("/requirements/999", json={"review_status": "accepted"}).status_code == 404
