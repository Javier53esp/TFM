from test_assessment import _req, _setup, _smart_llm, decide_by_keyword


def _opp(client):
    return client.post("/opportunities", json={"name": "A", "client": "C"}).json()["id"]


BODY = {
    "price": 1000,
    "contingency_pct": 10,
    "target_margin_pct": 20,
    "min_margin_pct": 5,
    "lines": [
        {"concept": "Equipo", "category": "personal", "amount": 500},
        {"concept": "Licencias", "category": "licencias", "amount": 300},
    ],
}


def test_defaults_without_data(client):
    r = client.get(f"/opportunities/{_opp(client)}/economics").json()
    assert r["results"]["verdict"] == "sin_precio" and r["results"]["total_cost"] == 0
    assert r["results"]["scenarios"] == [] and r["mandatory_gaps"] == 0


def test_calculation_is_done_by_code(client):
    oid = _opp(client)
    r = client.put(f"/opportunities/{oid}/economics", json=BODY).json()["results"]
    assert r["direct_cost"] == 800 and r["contingency"] == 80 and r["total_cost"] == 880
    assert r["margin"] == 120 and r["margin_pct"] == 12.0
    assert r["verdict"] == "ajustada"  # 12 % entre el mínimo (5) y el objetivo (20)
    assert r["price_for_target_margin"] == 1100.0  # 880 / 0,8
    assert r["by_category"] == {"personal": 500, "licencias": 300}
    sc = {s["name"]: s for s in r["scenarios"]}
    assert sc["Base"]["margin_pct"] == 12.0
    assert sc["Costes +20 %"]["cost"] == 1056.0 and sc["Costes +20 %"]["verdict"] == "no_viable"
    assert sc["Precio −10 %"]["price"] == 900.0
    # Se guarda y se recupera igual
    assert client.get(f"/opportunities/{oid}/economics").json()["results"] == r


def test_verdicts(client):
    oid = _opp(client)
    ok = client.put(f"/opportunities/{oid}/economics", json={**BODY, "price": 2000}).json()["results"]
    assert ok["verdict"] == "viable"
    bad = client.put(f"/opportunities/{oid}/economics", json={**BODY, "price": 800}).json()["results"]
    assert bad["verdict"] == "no_viable" and bad["margin"] < 0


def test_validation(client):
    oid = _opp(client)
    url = f"/opportunities/{oid}/economics"
    assert client.put(url, json={**BODY, "price": 0}).status_code == 422
    assert client.put(url, json={**BODY, "min_margin_pct": 30}).status_code == 422
    assert client.put(url, json={**BODY, "lines": [{"concept": "x", "amount": -5}]}).status_code == 422
    assert client.put(url, json={**BODY, "lines": [{"concept": "x", "category": "rara", "amount": 5}]}).status_code == 422
    assert client.put("/opportunities/999/economics", json=BODY).status_code == 404


def test_shows_mandatory_gaps_from_technical_check(client, pdf_bytes, use_llm):
    doc_id = _setup(client, use_llm, pdf_bytes, [_req("Certificación ISO 27001 en vigor"), _req("Reconocimiento óptico de caracteres OCR")])
    use_llm(_smart_llm(decide_by_keyword))
    client.post(f"/documents/{doc_id}/assess-requirements")
    oid = client.get(f"/documents/{doc_id}").json()["opportunity_id"]
    assert client.get(f"/opportunities/{oid}/economics").json()["mandatory_gaps"] == 1
