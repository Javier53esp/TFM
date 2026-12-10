import re

from conftest import FakeLLM

from app.ai.assessor import AssessmentBatch, AssessmentItem
from app.ai.schemas import ExtractedRequirement, ExtractionResult

PLIEGO = "El pliego exige la certificación ISO 27001 y reconocimiento óptico de caracteres."
ISO = "Certificaciones. La empresa dispone de la certificación ISO 27001 en vigor desde 2020."
OCR = "Servicios que no prestamos. No disponemos de producto propio de reconocimiento óptico de caracteres OCR."


def _req(text, mandatory=True, code=None):
    return ExtractedRequirement(
        code=code, text=text, category="tecnico", mandatory=mandatory, source_quote="El pliego exige"
    )


def _setup(client, use_llm, pdf_bytes, requirements, knowledge=True):
    """Crea documento con requisitos extraídos (IA falsa) y, si se pide, conocimiento."""
    opp = client.post("/opportunities", json={"name": "P"}).json()["id"]
    files = {"file": ("p.pdf", pdf_bytes(PLIEGO), "application/pdf")}
    doc_id = client.post(f"/opportunities/{opp}/documents", files=files).json()["id"]
    use_llm(FakeLLM(result=ExtractionResult(requirements=requirements)))
    client.post(f"/documents/{doc_id}/extract-requirements")
    if knowledge:
        for name, text in (("iso.md", ISO), ("ocr.md", OCR)):
            files = {"file": (name, text.encode(), "text/markdown")}
            assert client.post("/knowledge/documents", files=files, data={"category": "otro", "title": name}).status_code == 201
    return doc_id


def _smart_llm(decide):
    """IA falsa: lee los requisitos y evidencias del prompt y aplica `decide(req_text, evidences)`."""

    def respond(kwargs):
        prompt = kwargs["messages"][0]["content"]
        items = []
        for rid, body in re.findall(r'<requisito id="(\d+)"[^>]*>(.*?)</requisito>', prompt, re.S):
            evs = re.findall(r'<evidencia id="(\d+)" documento="([^"]*)">(.*?)</evidencia>', body, re.S)
            text = body.split("<evidencia")[0].strip()
            status, ids = decide(text, [(int(i), t) for i, _d, t in evs])
            items.append(AssessmentItem(requirement_id=int(rid), status=status, justification=f"Decisión sobre: {text}", evidence_chunk_ids=ids))
        return AssessmentBatch(assessments=items)

    return FakeLLM(result=respond)


def decide_by_keyword(text, evidences):
    if "ISO 27001" in text:
        ids = [i for i, t in evidences if "ISO 27001" in t]
        return "cumple", ids
    return "brecha", []


def test_assessment_end_to_end(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001 en vigor", code="RT-05"), _req("Reconocimiento óptico de caracteres OCR", mandatory=True)])
    fake = use_llm(_smart_llm(decide_by_keyword))

    r = client.post(f"/documents/{doc_id}/assess-requirements")
    assert r.status_code == 201
    assert r.json() == {"total": 2, "cumple": 1, "parcial": 0, "brecha": 1, "sin_evaluar": 0, "brechas_obligatorias": 1, "informativos": 0}

    rows = client.get(f"/documents/{doc_id}/assessments").json()
    iso = next(x for x in rows if x["requirement"]["code"] == "RT-05")
    assert iso["assessment"]["status"] == "cumple"
    assert iso["assessment"]["evidence"][0]["document_title"] == "iso.md"
    assert "ISO 27001" in iso["assessment"]["evidence"][0]["text"]
    ocr = next(x for x in rows if x["requirement"]["code"] is None)
    assert ocr["assessment"]["status"] == "brecha"
    assert ocr["assessment"]["evidence"] == []

    prompt = fake.messages.calls[0]["messages"][0]["content"]
    assert "<evidencia id=" in prompt  # la IA solo recibe fragmentos recuperados
    assert client.get(f"/documents/{doc_id}/assessment-summary").json()["cumple"] == 1


def test_fabricated_evidence_is_rejected_and_downgraded(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001")])

    def liar(kwargs):
        rid = int(re.search(r'<requisito id="(\d+)"', kwargs["messages"][0]["content"]).group(1))
        return AssessmentBatch(assessments=[AssessmentItem(requirement_id=rid, status="cumple", justification="Seguro que sí", evidence_chunk_ids=[9999])])

    use_llm(FakeLLM(result=liar))
    assert client.post(f"/documents/{doc_id}/assess-requirements").status_code == 201
    a = client.get(f"/documents/{doc_id}/assessments").json()[0]["assessment"]
    assert a["status"] == "brecha"
    assert a["evidence"] == []
    assert "Sin evidencia válida" in a["justification"]


def test_requirements_the_ai_skips_stay_unassessed(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001"), _req("Otra cosa")])
    def only_first(kwargs):
        batch = _smart_llm(decide_by_keyword).messages.result(kwargs)
        return AssessmentBatch(assessments=batch.assessments[:1])

    use_llm(FakeLLM(result=only_first))
    summary = client.post(f"/documents/{doc_id}/assess-requirements").json()
    assert summary["sin_evaluar"] == 1 and summary["cumple"] + summary["brecha"] == 1


def test_rejected_requirements_are_not_assessed(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001"), _req("Reconocimiento óptico OCR")])
    reqs = client.get(f"/documents/{doc_id}/requirements").json()
    client.patch(f"/requirements/{reqs[1]['id']}", json={"review_status": "rejected"})
    use_llm(_smart_llm(decide_by_keyword))
    assert client.post(f"/documents/{doc_id}/assess-requirements").json()["total"] == 1
    assert len(client.get(f"/documents/{doc_id}/assessments").json()) == 1


def test_batches_of_ten(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req(f"Requisito número {i} ISO 27001") for i in range(12)])
    fake = use_llm(_smart_llm(decide_by_keyword))
    assert client.post(f"/documents/{doc_id}/assess-requirements").json()["cumple"] == 12
    assert len(fake.messages.calls) == 2


def test_preconditions_and_replace(client, pdf_bytes, use_llm):
    # sin requisitos
    opp = client.post("/opportunities", json={"name": "P"}).json()["id"]
    files = {"file": ("p.pdf", pdf_bytes(PLIEGO), "application/pdf")}
    empty_doc = client.post(f"/opportunities/{opp}/documents", files=files).json()["id"]
    use_llm(_smart_llm(decide_by_keyword))
    assert client.post(f"/documents/{empty_doc}/assess-requirements").status_code == 409
    assert client.post("/documents/999/assess-requirements").status_code == 404

    # sin conocimiento
    no_kb = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001")], knowledge=False)
    use_llm(_smart_llm(decide_by_keyword))
    r = client.post(f"/documents/{no_kb}/assess-requirements")
    assert r.status_code == 409 and "conocimiento" in r.json()["detail"]

    # repetir exige replace
    for name, text in (("iso.md", ISO),):
        client.post("/knowledge/documents", files={"file": (name, text.encode(), "text/markdown")}, data={"category": "otro"})
    assert client.post(f"/documents/{no_kb}/assess-requirements").status_code == 201
    assert client.post(f"/documents/{no_kb}/assess-requirements").status_code == 409
    assert client.post(f"/documents/{no_kb}/assess-requirements?replace=true").status_code == 201
    assert client.get(f"/documents/{no_kb}/assessment-summary").json()["total"] == 1


def test_ai_failure_keeps_previous_assessment(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001")])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")
    use_llm(FakeLLM(result=None, stop_reason="refusal"))
    assert client.post(f"/documents/{doc_id}/assess-requirements?replace=true").status_code == 502
    assert client.get(f"/documents/{doc_id}/assessment-summary").json()["cumple"] == 1


def test_human_can_correct_an_assessment(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Reconocimiento óptico OCR")])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")
    a = client.get(f"/documents/{doc_id}/assessments").json()[0]["assessment"]
    assert a["human_modified"] is False
    r = client.patch(f"/assessments/{a['id']}", json={"status": "parcial", "justification": "Se subcontrata"})
    assert r.status_code == 200 and r.json()["status"] == "parcial" and r.json()["human_modified"] is True
    assert client.patch(f"/assessments/{a['id']}", json={"status": "inventado"}).status_code == 422
    assert client.patch("/assessments/999", json={"status": "cumple"}).status_code == 404
    assert client.get(f"/documents/{doc_id}/assessment-summary").json()["parcial"] == 1


def test_reextracting_requirements_removes_their_assessments(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001")])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")
    use_llm(FakeLLM(result=ExtractionResult(requirements=[_req("Nuevo requisito")])))
    assert client.post(f"/documents/{doc_id}/extract-requirements?replace=true").status_code == 201
    assert client.get(f"/documents/{doc_id}/assessment-summary").json() == {"total": 1, "cumple": 0, "parcial": 0, "brecha": 0, "sin_evaluar": 1, "brechas_obligatorias": 0, "informativos": 0}


def test_informative_requirements_are_not_assessed(client, pdf_bytes, use_llm):
    info = ExtractedRequirement(
        code=None, text="Presupuesto base 90.000 euros", category="informativo", mandatory=True, source_quote="El pliego exige"
    )
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001 en vigor"), info])
    fake = use_llm(_smart_llm(decide_by_keyword))

    summary = client.post(f"/documents/{doc_id}/assess-requirements").json()
    assert summary["total"] == 1 and summary["informativos"] == 1
    assert summary["cumple"] == 1 and summary["sin_evaluar"] == 0
    assert "Presupuesto" not in fake.messages.calls[0]["messages"][0]["content"]


def test_duplicate_codes_get_letter_suffix():
    from app.ai.extractor import unique_codes

    reqs = [_req("a", code="RT-05"), _req("b", code="RT-05"), _req("c", code="RT-06"), _req("d")]
    assert [r.code for r in unique_codes(reqs)] == ["RT-05a", "RT-05b", "RT-06", None]


def test_export_to_excel(client, pdf_bytes, use_llm):
    from io import BytesIO

    from openpyxl import load_workbook

    info = ExtractedRequirement(
        code=None, text="Presupuesto base 90.000 euros", category="informativo", mandatory=True, source_quote="El pliego exige"
    )
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001 en vigor", code="RT-05"), _req("OCR"), info])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")

    r = client.get(f"/documents/{doc_id}/export.xlsx")
    assert r.status_code == 200
    assert "spreadsheetml" in r.headers["content-type"] and "attachment" in r.headers["content-disposition"]
    rows = list(load_workbook(BytesIO(r.content)).active.iter_rows(values_only=True))
    assert rows[0][0] == "Código" and len(rows) == 4
    estados = {row[3]: row[4] for row in rows[1:]}
    assert estados["Certificación ISO 27001 en vigor"] == "Cumple"
    assert estados["OCR"] == "Brecha"
    assert estados["Presupuesto base 90.000 euros"] == "Informativo"
    assert "iso.md" in rows[1][6]


def test_export_needs_requirements(client, pdf_bytes):
    opp = client.post("/opportunities", json={"name": "P"}).json()["id"]
    doc_id = client.post(f"/opportunities/{opp}/documents", files={"file": ("p.pdf", pdf_bytes(PLIEGO), "application/pdf")}).json()["id"]
    assert client.get(f"/documents/{doc_id}/export.xlsx").status_code == 409
    assert client.get("/documents/999/export.xlsx").status_code == 404
