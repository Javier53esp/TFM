import json
import re

import pytest
from conftest import FakeEmbedder, FakeLLM

from app.ai import evaluate
from app.ai.assessor import AssessmentBatch, AssessmentItem
from app.ai.schemas import ExtractedRequirement

PLIEGO = "El licitador deberá aportar la certificación ISO 27001. El plazo de entrega será de 15 días."


def _gold(quote, status=None, **kw):
    return evaluate.GoldRequirement(code=None, text=quote, quote=quote, status=status, **kw)


def _ext(quote, category="tecnico", mandatory=True):
    return ExtractedRequirement(code=None, text=quote, category=category, mandatory=mandatory, source_quote=quote)


def test_extraccion_cobertura_y_precision():
    gold = [_gold("certificación ISO 27001 vigente"), _gold("plazo de entrega de 15 días"), _gold("equipo de cinco personas")]
    extracted = [_ext("certificación ISO 27001 vigente"), _ext("plazo de entrega de 15 días"), _ext("algo que no está en la referencia")]
    m = evaluate.extraction_metrics(gold, extracted, PLIEGO)
    assert m["encontrados"] == 2
    assert m["cobertura"] == pytest.approx(2 / 3)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["no_encontrados"] == ["equipo de cinco personas"]
    assert m["sobrantes"] == ["algo que no está en la referencia"]
    assert m["citas_verificadas"] == 0  # las citas inventadas del test no están en el pliego


def test_emparejamiento_uno_a_uno():
    gold = [_gold("certificación ISO 27001")]
    extracted = [_ext("certificación ISO 27001"), _ext("certificación ISO 27001 vigente")]
    m = evaluate.extraction_metrics(gold, extracted)
    assert m["encontrados"] == 1 and m["precision"] == 0.5 and m["cobertura"] == 1.0


def test_extraccion_acuerdo_categoria_y_obligatorio():
    gold = [_gold("certificación ISO 27001", category="tecnico", mandatory=True)]
    m = evaluate.extraction_metrics(gold, [_ext("certificación ISO 27001", category="equipo", mandatory=True)])
    assert m["acuerdo_categoria"] == 0.0 and m["acuerdo_obligatorio"] == 1.0


def test_extraccion_sin_nada():
    m = evaluate.extraction_metrics([_gold("a b c")], [])
    assert m["cobertura"] == 0.0 and m["precision"] is None


def test_kappa():
    perfect = [("cumple", "cumple"), ("brecha", "brecha"), ("parcial", "parcial")]
    assert evaluate.cohen_kappa(perfect) == pytest.approx(1.0)
    assert evaluate.cohen_kappa([]) is None
    # concordancia igual a la esperada por azar -> 0
    chance = [("cumple", "cumple"), ("cumple", "brecha"), ("brecha", "cumple"), ("brecha", "brecha")]
    assert evaluate.cohen_kappa(chance) == pytest.approx(0.0)


def test_metricas_contraste():
    pairs = [("cumple", "cumple"), ("brecha", "cumple"), ("cumple", "brecha"), ("parcial", None)]
    m = evaluate.assessment_metrics(pairs, [True, False])
    assert m["concordancia"] == pytest.approx(1 / 3)
    assert (m["falsos_cumple"], m["falsas_brechas"], m["sin_respuesta"]) == (1, 1, 1)
    assert m["matriz"]["brecha"]["cumple"] == 1
    assert m["recuperacion"] == 0.5


def test_cargar_referencia(tmp_path):
    f = tmp_path / "ref.json"
    f.write_text(json.dumps({"pliego": "p.pdf", "revisado": True, "requisitos": [{"texto": "x", "contraste": "cumple"}]}))
    g = evaluate.load_gold(f)
    assert g.reviewed and g.requirements[0].status == "cumple"
    f.write_text(json.dumps({"pliego": "p.pdf", "requisitos": [{"texto": "x", "contraste": "quizá"}]}))
    with pytest.raises(ValueError, match="contraste"):
        evaluate.load_gold(f)


def test_contraste_de_extremo_a_extremo(tmp_path):
    (tmp_path / "iso.md").write_text("La empresa dispone de la certificación ISO 27001 en vigor.")
    (tmp_path / "ocr.md").write_text("No disponemos de producto propio de reconocimiento óptico de caracteres.")
    corpus = evaluate.Corpus(tmp_path, FakeEmbedder())
    gold = [
        _gold("certificación ISO 27001", "cumple", evidence_in=["iso.md"]),
        _gold("reconocimiento óptico de caracteres", "brecha", evidence_in=["ocr.md"]),
    ]

    def answer(kwargs):
        text = kwargs["messages"][0]["content"]
        items = []
        for rid, body in re.findall(r'<requisito id="(\d+)"[^>]*>\n(.*?)\n', text):
            chunk = re.search(rf'<requisito id="{rid}".*?<evidencia id="(\d+)"', text, re.S).group(1)
            ok = "ISO" in body
            items.append(AssessmentItem(requirement_id=int(rid), status="cumple" if ok else "brecha",
                                        justification="x", evidence_chunk_ids=[int(chunk)] if ok else []))
        return AssessmentBatch(assessments=items)

    m = evaluate.run_assessment(gold, corpus, FakeLLM(result=answer))
    assert m["concordancia"] == 1.0 and m["recuperacion"] == 1.0


def test_informe_avisa_si_la_referencia_no_esta_revisada():
    gold = evaluate.Gold("p.pdf", None, False, [])
    ext = evaluate.extraction_metrics([_gold("a b c")], [_ext("a b c")])
    report = evaluate.build_report(gold, "modelo", [ext, ext], [])
    assert "no está marcada como revisada" in report and "Cobertura" in report
    assert evaluate.summarize([0.5, 1.0]) == "0.75 (mín. 0.50, máx. 1.00)"
