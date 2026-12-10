"""Medición de la calidad de la IA frente a una referencia hecha por una persona.

Dos medidas, cada una con su propia referencia (un JSON, ver data/evaluacion/README.md):

* **Extracción**: cobertura (¿cuántos requisitos de la referencia encontró la IA?) y
  precisión (¿cuántos de los que devolvió están en la referencia?).
* **Contraste**: concordancia entre el veredicto de la IA (cumple / parcial / brecha) y el
  de la persona, con el índice kappa de Cohen y la matriz de confusión. El contraste se
  ejecuta sobre los requisitos de la REFERENCIA (no sobre los extraídos), para que un fallo
  de la extracción no contamine la medida del contraste.

Uso (desde `backend`, con la clave de la API configurada):

    python -m app.ai.evaluate plantilla ../data/demo/pliegos/04_pliego_breve_software_gestion.pdf -o ref.json
    python -m app.ai.evaluate medir ref.json --repeticiones 3 --salida informe.md

Las funciones de métricas son puras (sin IA), para poder probarlas sin clave.
"""

import argparse
import json
import re
import statistics
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from ..config import settings
from ..pdf import extract_text
from ..readers import read_document
from .assessor import Evidence, RequirementInput, assess_requirements
from .embeddings import chunk_text, get_embedder
from .extractor import extract_requirements, quote_is_verified

STATUSES = ("cumple", "parcial", "brecha")
MATCH_THRESHOLD = 0.4  # similitud mínima (Jaccard de palabras) para dar por encontrado un requisito
EVIDENCES = 8  # igual que en la aplicación (assessment.EVIDENCES_PER_REQUIREMENT)


# --------------------------------------------------------------------------- referencia


@dataclass
class GoldRequirement:
    code: str | None
    text: str
    quote: str
    category: str | None = None
    mandatory: bool | None = None
    status: str | None = None  # cumple / parcial / brecha; None = sin valorar
    evidence_in: list[str] = field(default_factory=list)  # archivos del corpus donde está la prueba


@dataclass
class Gold:
    pliego: str
    corpus: str | None
    reviewed: bool
    requirements: list[GoldRequirement]


def load_gold(path: Path) -> Gold:
    data = json.loads(path.read_text(encoding="utf-8"))
    reqs = []
    for i, r in enumerate(data.get("requisitos", []), 1):
        status = r.get("contraste")
        if status is not None and status not in STATUSES:
            raise ValueError(f"Requisito {i}: «contraste» debe ser cumple, parcial o brecha (es {status!r}).")
        if not (r.get("cita") or r.get("texto")):
            raise ValueError(f"Requisito {i}: falta «cita» o «texto».")
        reqs.append(
            GoldRequirement(
                code=r.get("codigo"),
                text=r.get("texto", ""),
                quote=r.get("cita", ""),
                category=r.get("categoria"),
                mandatory=r.get("obligatorio"),
                status=status,
                evidence_in=r.get("evidencia_en", []),
            )
        )
    return Gold(data["pliego"], data.get("corpus"), bool(data.get("revisado")), reqs)


# --------------------------------------------------------------------------- extracción


def _words(text: str) -> set[str]:
    plain = unicodedata.normalize("NFD", text.lower())
    plain = "".join(c for c in plain if unicodedata.category(c) != "Mn")
    return set(re.findall(r"[a-z0-9]+", plain))


def _jaccard(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def similarity(gold: GoldRequirement, extracted) -> float:
    """Parecido entre un requisito de la referencia y uno extraído (cita con cita, texto con texto)."""
    scores = []
    if gold.quote:
        scores.append(_jaccard(gold.quote, extracted.source_quote))
    if gold.text:
        scores.append(_jaccard(gold.text, extracted.text))
    return max(scores, default=0.0)


def match_requirements(gold: list[GoldRequirement], extracted: list) -> list[tuple[int, int, float]]:
    """Emparejamiento uno a uno (los pares más parecidos primero). Devuelve (i_ref, i_extraído, parecido)."""
    pairs = sorted(
        ((similarity(g, e), gi, ei) for gi, g in enumerate(gold) for ei, e in enumerate(extracted)),
        reverse=True,
    )
    used_g: set[int] = set()
    used_e: set[int] = set()
    matched = []
    for score, gi, ei in pairs:
        if score < MATCH_THRESHOLD:
            break
        if gi in used_g or ei in used_e:
            continue
        used_g.add(gi)
        used_e.add(ei)
        matched.append((gi, ei, score))
    return sorted(matched)


def _ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def extraction_metrics(gold: list[GoldRequirement], extracted: list, document_text: str | None = None) -> dict:
    matched = match_requirements(gold, extracted)
    tp = len(matched)
    recall = _ratio(tp, len(gold))
    precision = _ratio(tp, len(extracted))
    f1 = 2 * precision * recall / (precision + recall) if precision and recall else (0.0 if tp == 0 else None)
    cat_pairs = [(gold[g].category, extracted[e].category) for g, e, _ in matched if gold[g].category]
    man_pairs = [(gold[g].mandatory, extracted[e].mandatory) for g, e, _ in matched if gold[g].mandatory is not None]
    found_g = {g for g, _, _ in matched}
    found_e = {e for _, e, _ in matched}
    return {
        "referencia": len(gold),
        "extraidos": len(extracted),
        "encontrados": tp,
        "cobertura": recall,
        "precision": precision,
        "f1": f1,
        "acuerdo_categoria": _ratio(sum(a == b for a, b in cat_pairs), len(cat_pairs)),
        "acuerdo_obligatorio": _ratio(sum(a == b for a, b in man_pairs), len(man_pairs)),
        "citas_verificadas": (
            _ratio(sum(quote_is_verified(e.source_quote, document_text) for e in extracted), len(extracted))
            if document_text is not None
            else None
        ),
        "no_encontrados": [gold[i].code or gold[i].text[:60] for i in range(len(gold)) if i not in found_g],
        "sobrantes": [extracted[i].code or extracted[i].text[:60] for i in range(len(extracted)) if i not in found_e],
    }


# --------------------------------------------------------------------------- contraste


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Concordancia corregida por azar: 1 = total, 0 = la que habría por azar. None si no se puede calcular."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    expected = sum(
        (sum(a == s for a, _ in pairs) / n) * (sum(b == s for _, b in pairs) / n) for s in STATUSES
    )
    if expected == 1:
        return 1.0 if observed == 1 else None
    return (observed - expected) / (1 - expected)


def assessment_metrics(pairs: list[tuple[str, str | None]], retrieval: list[bool] | None = None) -> dict:
    """`pairs`: (veredicto de la persona, veredicto de la IA o None si no lo devolvió)."""
    answered = [(h, a) for h, a in pairs if a is not None]
    matrix = {h: {a: 0 for a in STATUSES} for h in STATUSES}
    for h, a in answered:
        matrix[h][a] += 1
    return {
        "valorados": len(pairs),
        "sin_respuesta": len(pairs) - len(answered),
        "concordancia": _ratio(sum(h == a for h, a in answered), len(answered)),
        "kappa": cohen_kappa(answered),
        # el error más peligroso: la IA da por bueno algo que la persona no
        "falsos_cumple": sum(1 for h, a in answered if a == "cumple" and h != "cumple"),
        # el error más caro: se descartaría una oportunidad que se podía cubrir
        "falsas_brechas": sum(1 for h, a in answered if a == "brecha" and h != "brecha"),
        "matriz": matrix,  # matriz[persona][ia]
        "recuperacion": _ratio(sum(retrieval), len(retrieval)) if retrieval else None,
    }


class Corpus:
    """Corpus corporativo en memoria (mismo troceado y embeddings que la aplicación, sin base de datos)."""

    def __init__(self, folder: Path, embedder=None):
        self.embedder = embedder or get_embedder()
        self.chunks: list[Evidence] = []
        texts = []
        for n, path in enumerate(sorted(p for p in folder.iterdir() if p.is_file() and p.name.lower() != "readme.md")):
            text, _pages, _ext = read_document(path.name, path.read_bytes())
            for piece in chunk_text(text):
                self.chunks.append(Evidence(len(self.chunks) + 1, n + 1, path.name, piece, 0.0))
                texts.append(piece)
        self.vectors = self.embedder.embed(texts) if texts else []

    def search(self, vector: list[float], limit: int = EVIDENCES) -> list[Evidence]:
        from ..knowledge import _cosine

        scored = sorted(
            ((_cosine(vector, v), c) for v, c in zip(self.vectors, self.chunks, strict=True)),
            key=lambda p: p[0],
            reverse=True,
        )
        return [Evidence(c.chunk_id, c.document_id, c.document_title, c.text, round(s, 4)) for s, c in scored[:limit]]


def run_assessment(gold: list[GoldRequirement], corpus: Corpus, client=None) -> dict:
    """Contrasta con la IA los requisitos de la referencia que tienen veredicto humano y mide la concordancia."""
    rated = [g for g in gold if g.status]
    vectors = corpus.embedder.embed([g.text or g.quote for g in rated])
    inputs, retrieval = [], []
    for i, (g, vec) in enumerate(zip(rated, vectors, strict=True), 1):
        evidences = corpus.search(vec)
        inputs.append(RequirementInput(i, g.code, g.text or g.quote, bool(g.mandatory), evidences))
        if g.evidence_in:
            retrieval.append(any(e.document_title in g.evidence_in for e in evidences))
    results = {r.requirement_id: r.status for r in assess_requirements(inputs, client=client)}
    pairs = [(g.status, results.get(i)) for i, g in enumerate(rated, 1)]
    return assessment_metrics(pairs, retrieval)


# --------------------------------------------------------------------------- repeticiones e informe


def _pct(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.0f} %"


def _num(x: float | None) -> str:
    return "—" if x is None else f"{x:.2f}"


def summarize(values: list[float | None]) -> str:
    """Media y rango de una métrica en varias repeticiones (los None se ignoran)."""
    vals = [v for v in values if v is not None]
    if not vals:
        return "—"
    if len(vals) == 1:
        return f"{vals[0]:.2f}"
    return f"{statistics.mean(vals):.2f} (mín. {min(vals):.2f}, máx. {max(vals):.2f})"


def build_report(gold: Gold, model: str, extraction: list[dict], assessment: list[dict]) -> str:
    n = len(extraction) or len(assessment)
    lines = ["# Informe de calidad de la IA", "", f"- Pliego: `{gold.pliego}`", f"- Modelo: `{model}`", f"- Repeticiones: {n}"]
    if not gold.reviewed:
        lines += [
            "",
            "> **Aviso:** la referencia no está marcada como revisada (`\"revisado\": true`). "
            + "Estos números no son una medición válida hasta que una persona la revise.",
        ]
    if extraction:
        lines += ["", "## Extracción de requisitos", "", "| Métrica | Valor |", "|---|---|"]
        e0 = extraction[0]
        lines.append(f"| Requisitos en la referencia / extraídos (1.ª rep.) | {e0['referencia']} / {e0['extraidos']} |")
        for key, label in [("cobertura", "Cobertura (recall)"), ("precision", "Precisión"), ("f1", "F1"),
                           ("acuerdo_categoria", "Acuerdo de categoría"), ("acuerdo_obligatorio", "Acuerdo obligatorio/opcional"),
                           ("citas_verificadas", "Citas verificadas")]:
            lines.append(f"| {label} | {summarize([m[key] for m in extraction])} |")
        lines += ["", f"No encontrados (1.ª rep.): {', '.join(e0['no_encontrados']) or 'ninguno'}",
                  f"Sobrantes (1.ª rep.; pueden ser requisitos reales que la referencia no recoge): {', '.join(e0['sobrantes']) or 'ninguno'}"]
    if assessment:
        a0 = assessment[0]
        lines += ["", "## Contraste", "", "| Métrica | Valor |", "|---|---|",
                  f"| Requisitos valorados por la persona | {a0['valorados']} |"]
        for key, label in [("concordancia", "Concordancia"), ("kappa", "Kappa de Cohen"),
                           ("falsos_cumple", "Falsos «cumple»"), ("falsas_brechas", "Falsas «brecha»"),
                           ("sin_respuesta", "Sin respuesta de la IA"), ("recuperacion", "Recuperación de la evidencia")]:
            lines.append(f"| {label} | {summarize([m[key] for m in assessment])} |")
        lines += ["", "Matriz de confusión (1.ª rep.; filas = persona, columnas = IA):", "",
                  "| | cumple | parcial | brecha |", "|---|---|---|---|"]
        for h in STATUSES:
            lines.append(f"| {h} | " + " | ".join(str(a0["matriz"][h][s]) for s in STATUSES) + " |")
        if a0["valorados"] < 20:
            lines += ["", f"Con solo {a0['valorados']} requisitos el kappa es muy inestable: úsalo como indicio, no como cifra definitiva."]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- línea de comandos


def _read_pliego(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return extract_text(path.read_bytes())[0]
    return read_document(path.name, path.read_bytes())[0]


def cmd_template(args) -> None:
    pliego = Path(args.pliego)
    text = _read_pliego(pliego)
    print(f"Llamando a la IA ({settings.llm_model_name}) para preparar el borrador...", file=sys.stderr)
    reqs = extract_requirements(text)
    out = {
        "pliego": pliego.name,
        "corpus": "../demo/empresa",
        "revisado": False,
        "instrucciones": (
            "Este borrador sale de la IA: corrígelo SIN fiarte de él. Borra lo que no sea un requisito, añade los que "
            "falten (cita literal del pliego), ajusta categoría y obligatorio, y rellena «contraste» "
            "(cumple, parcial o brecha) según el corpus. «evidencia_en» (opcional): archivos del corpus que lo demuestran. "
            "Al terminar pon «revisado»: true. Los datos del contrato (categoria informativo) no llevan «contraste»."
        ),
        "requisitos": [
            {"codigo": r.code, "texto": r.text, "cita": r.source_quote, "categoria": r.category,
             "obligatorio": r.mandatory, "contraste": None, "evidencia_en": []}
            for r in reqs
        ],
    }
    Path(args.salida).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Borrador con {len(reqs)} requisitos guardado en {args.salida}")


def cmd_measure(args) -> None:
    gold_path = Path(args.referencia).resolve()
    gold = load_gold(gold_path)
    if args.modelo:
        settings.llm_model = args.modelo
    pliego = gold_path.parent / gold.pliego
    if not pliego.exists():  # por defecto, junto a los pliegos de demostración
        pliego = gold_path.parent.parent / "demo" / "pliegos" / gold.pliego
    text = _read_pliego(pliego)
    corpus = Corpus(gold_path.parent / gold.corpus) if gold.corpus and any(g.status for g in gold.requirements) and not args.sin_contraste else None
    extraction, assessment = [], []
    for i in range(args.repeticiones):
        print(f"Repetición {i + 1}/{args.repeticiones}...", file=sys.stderr)
        if not args.sin_extraccion:
            extraction.append(extraction_metrics(gold.requirements, extract_requirements(text), text))
        if corpus:
            assessment.append(run_assessment(gold.requirements, corpus))
    report = build_report(gold, settings.llm_model_name, extraction, assessment)
    if args.salida:
        Path(args.salida).write_text(report, encoding="utf-8")
        Path(args.salida).with_suffix(".json").write_text(
            json.dumps({"modelo": settings.llm_model_name, "extraccion": extraction, "contraste": assessment},
                       ensure_ascii=False, indent=2), encoding="utf-8")
    print(report)


def main() -> None:
    parser = argparse.ArgumentParser(description="Mide la calidad de la IA frente a una referencia humana.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("plantilla", help="genera un borrador de referencia a partir de un pliego (para corregirlo)")
    t.add_argument("pliego")
    t.add_argument("-o", "--salida", required=True)
    t.set_defaults(func=cmd_template)
    m = sub.add_parser("medir", help="compara la IA con una referencia revisada")
    m.add_argument("referencia")
    m.add_argument("--repeticiones", type=int, default=1)
    m.add_argument("--modelo", help="modelo a probar (por defecto el de LLM_MODEL)")
    m.add_argument("--salida", help="guarda el informe en .md (y las cifras en .json)")
    m.add_argument("--sin-extraccion", action="store_true")
    m.add_argument("--sin-contraste", action="store_true")
    m.set_defaults(func=cmd_measure)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
