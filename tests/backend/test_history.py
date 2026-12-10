from test_improvement import _improver_llm, _prepared


def _opp(client, name, customer):
    return client.post("/opportunities", json={"name": name, "client": customer}).json()["id"]


def test_result_defaults_and_update(client):
    oid = _opp(client, "A", "Cliente SA")
    assert client.get(f"/opportunities/{oid}/result").json() == {"status": "en_preparacion", "amount": None, "notes": ""}
    r = client.put(f"/opportunities/{oid}/result", json={"status": "ganada", "amount": 1200.5, "notes": " Buen precio "})
    assert r.status_code == 200
    assert client.get(f"/opportunities/{oid}/result").json() == {"status": "ganada", "amount": 1200.5, "notes": "Buen precio"}
    client.put(f"/opportunities/{oid}/result", json={"status": "perdida"})
    assert client.get(f"/opportunities/{oid}/result").json()["status"] == "perdida"


def test_result_validation_and_404(client):
    oid = _opp(client, "A", "X")
    assert client.put(f"/opportunities/{oid}/result", json={"status": "rara"}).status_code == 422
    assert client.put(f"/opportunities/{oid}/result", json={"status": "ganada", "amount": -1}).status_code == 422
    assert client.get("/opportunities/999/result").status_code == 404
    assert client.get("/opportunities/999/history").status_code == 404


def test_history_by_client_and_success_rate(client):
    a = _opp(client, "A", "Cliente SA")
    b = _opp(client, "B", "  cliente sa ")
    c = _opp(client, "C", "Cliente SA")
    d = _opp(client, "D", "Otro")
    client.put(f"/opportunities/{b}/result", json={"status": "ganada", "amount": 100})
    client.put(f"/opportunities/{c}/result", json={"status": "perdida", "notes": "Más barata la competencia"})
    client.put(f"/opportunities/{d}/result", json={"status": "ganada"})

    h = client.get(f"/opportunities/{a}/history").json()
    assert h["client"] == "Cliente SA"
    assert {i["name"] for i in h["items"]} == {"B", "C"}
    assert h["stats"] == {"total": 2, "ganadas": 1, "perdidas": 1, "success_rate": 50.0}
    lost = next(i for i in h["items"] if i["name"] == "C")
    assert lost["notes"] == "Más barata la competencia"


def test_history_without_client_or_decisions(client):
    a = _opp(client, "A", "")
    h = client.get(f"/opportunities/{a}/history").json()
    assert h["client"] is None and h["items"] == []
    assert h["stats"]["success_rate"] is None
    b = _opp(client, "B", "Z")
    _opp(client, "C", "Z")
    assert client.get(f"/opportunities/{b}/history").json()["stats"]["success_rate"] is None


def test_offer_texts_of_previous_offer(client, pdf_bytes, use_llm):
    doc_id = _prepared(client, pdf_bytes, use_llm)
    use_llm(_improver_llm())
    assert client.post(f"/documents/{doc_id}/improvements").status_code == 201
    old = client.get(f"/documents/{doc_id}").json()["opportunity_id"]
    texts = client.get(f"/opportunities/{old}/offer-texts").json()
    assert texts and "COMPLETAR" in texts[0]["offer_text"] and texts[0]["document"] == "p.pdf"
