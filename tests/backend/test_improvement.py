import re
from io import BytesIO

from conftest import FakeLLM
from openpyxl import load_workbook
from test_assessment import _req, _setup, _smart_llm, decide_by_keyword

from app.ai.improver import RecommendationBatch, RecommendationItem, ReviewResult
from app.ai.llm import LLMError


def _rec(rid, kind="comprometer_en_oferta", risk="alto", action="Hacer algo.", offer_text="Texto [COMPLETAR: dato]."):
    return RecommendationItem(requirement_id=rid, kind=kind, risk=risk, action=action, offer_text=offer_text)


def _improver_llm(review=None, only=None):
    """IA falsa: devuelve una propuesta por cada requisito del prompt (o solo para `only`)."""

    def respond(kwargs):
        if "revisión global" in kwargs["system"]:
            return review or ReviewResult(summary="Viable con riesgos.", inconsistencies=["Ninguna grave"], differentials=["Certificaciones vigentes"])
        ids = [int(i) for i in re.findall(r'<requisito id="(\d+)"', kwargs["messages"][0]["content"])]
        return RecommendationBatch(recommendations=[_rec(i) for i in ids if only is None or i in only])

    return FakeLLM(result=respond)


def _prepared(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001 en vigor", code="RT-05"), _req("Reconocimiento óptico de caracteres OCR")])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")
    return doc_id


def test_improvements_only_for_gaps_and_global_review(client, pdf_bytes, use_llm):
    doc_id = _prepared(client, pdf_bytes, use_llm)
    fake = use_llm(_improver_llm())

    r = client.post(f"/documents/{doc_id}/improvements")
    assert r.status_code == 201
    body = r.json()
    assert len(body["recommendations"]) == 1  # solo el OCR (brecha); la ISO 27001 cumple
    assert body["recommendations"][0]["risk"] == "alto" and "[COMPLETAR" in body["recommendations"][0]["offer_text"]
    assert body["review"]["summary"] == "Viable con riesgos." and body["review"]["differentials"] == ["Certificaciones vigentes"]
    # La IA solo recibió el requisito en brecha
    gap_prompt = fake.messages.calls[0]["messages"][0]["content"]
    assert "OCR" in gap_prompt and "ISO 27001" not in gap_prompt
    # ...y la revisión global recibió ambos
    assert "ISO 27001" in fake.messages.calls[1]["messages"][0]["content"]
    assert client.get(f"/documents/{doc_id}/improvements").json() == body


def test_ignores_unknown_ids_and_requires_assessment_first(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("OCR")])
    assert client.post(f"/documents/{doc_id}/improvements").status_code == 409  # sin contraste aún
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")

    def respond(kwargs):
        if "revisión global" in kwargs["system"]:
            return ReviewResult(summary="x", inconsistencies=[], differentials=[])
        return RecommendationBatch(recommendations=[_rec(9999)])  # id inventado

    use_llm(FakeLLM(result=respond))
    assert client.post(f"/documents/{doc_id}/improvements").json()["recommendations"] == []


def test_replace_ai_failure_and_human_edit(client, pdf_bytes, use_llm):
    doc_id = _prepared(client, pdf_bytes, use_llm)
    use_llm(_improver_llm())
    first = client.post(f"/documents/{doc_id}/improvements").json()
    assert client.post(f"/documents/{doc_id}/improvements").status_code == 409

    # Si la IA falla al repetir, se conserva lo anterior
    use_llm(FakeLLM(error=LLMError("caída")))
    assert client.post(f"/documents/{doc_id}/improvements?replace=true").status_code == 502
    assert client.get(f"/documents/{doc_id}/improvements").json() == first

    rec_id = first["recommendations"][0]["id"]
    r = client.patch(f"/recommendations/{rec_id}", json={"action": "Acción corregida"})
    assert r.json()["action"] == "Acción corregida" and r.json()["human_modified"] is True
    assert client.patch("/recommendations/999", json={}).status_code == 404

    use_llm(_improver_llm())
    again = client.post(f"/documents/{doc_id}/improvements?replace=true").json()
    assert again["recommendations"][0]["human_modified"] is False


def test_repeating_the_assessment_clears_the_improvements(client, pdf_bytes, use_llm):
    doc_id = _prepared(client, pdf_bytes, use_llm)
    use_llm(_improver_llm())
    client.post(f"/documents/{doc_id}/improvements")
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements?replace=true")
    assert client.get(f"/documents/{doc_id}/improvements").json() == {"review": None, "recommendations": []}


def test_excel_includes_recommendations_and_global_review(client, pdf_bytes, use_llm):
    doc_id = _prepared(client, pdf_bytes, use_llm)
    use_llm(_improver_llm())
    client.post(f"/documents/{doc_id}/improvements")
    wb = load_workbook(BytesIO(client.get(f"/documents/{doc_id}/export.xlsx").content))
    rows = list(wb["Contraste"].iter_rows(values_only=True))
    assert rows[0][10:] == ("Riesgo", "Acción recomendada (IA)", "Borrador de texto para la oferta (IA)")
    ocr = next(r for r in rows[1:] if "óptico" in r[3])
    assert ocr[10] == "Alto" and ocr[11] == "Hacer algo."
    glob = list(wb["Revisión global"].iter_rows(values_only=True))
    assert glob[0] == ("Resumen (IA)", "Viable con riesgos.")
    assert ("Posible diferencial", "Certificaciones vigentes") in glob


def test_improvements_require_login(auth_client):
    assert auth_client.post("/documents/1/improvements").status_code == 401
    assert auth_client.patch("/recommendations/1", json={}).status_code == 401
