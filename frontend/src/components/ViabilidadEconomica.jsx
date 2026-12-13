import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "./Feedback.jsx";
import Ayuda from "./Ayuda.jsx";

const CATEGORIAS = { personal: "Personal", subcontratacion: "Subcontratación", licencias: "Licencias", infraestructura: "Infraestructura", otros: "Otros" };
const VEREDICTO = {
  viable: { text: "Viable", icon: "✓", cls: "ok" },
  ajustada: { text: "Ajustada", icon: "◐", cls: "warn" },
  no_viable: { text: "No viable", icon: "✕", cls: "bad" },
  sin_precio: { text: "Falta el precio", icon: "–", cls: "none" },
};
const eur = (n) => new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" }).format(n);
const num = (v) => (v === "" || v === null ? null : Number(v));

function Veredicto({ v }) {
  const s = VEREDICTO[v];
  return <span className={`chip chip-${s.cls}`}><span aria-hidden="true">{s.icon}</span> {s.text}</span>;
}

/** Costes y precio los escribe una persona; márgenes, escenarios y veredicto los calcula el código. */
export default function ViabilidadEconomica({ oppId }) {
  const eco = useFetch(() => api.getEconomics(oppId), [oppId]);
  const action = useAction();
  const [form, setForm] = useState(null);
  const [out, setOut] = useState(null);

  useEffect(() => {
    if (!eco.data) return;
    const i = eco.data.inputs;
    setOut(eco.data);
    setForm({ price: i.price ?? "", contingency: i.contingency_pct, target: i.target_margin_pct, min: i.min_margin_pct, lines: i.lines.map((l) => ({ ...l })) });
  }, [eco.data]);

  if (eco.loading || !form) return eco.error ? <ErrorBanner error={eco.error} /> : <Loading />;

  const setLine = (n, patch) => setForm({ ...form, lines: form.lines.map((l, k) => (k === n ? { ...l, ...patch } : l)) });

  async function save(e) {
    e.preventDefault();
    const data = await action.run(() =>
      api.saveEconomics(oppId, {
        price: num(form.price),
        contingency_pct: num(form.contingency) ?? 0,
        target_margin_pct: num(form.target) ?? 0,
        min_margin_pct: num(form.min) ?? 0,
        lines: form.lines.map((l) => ({ concept: l.concept, category: l.category, amount: num(l.amount) ?? 0 })),
      })
    );
    if (data) setOut(data);
  }

  const r = out.results;
  return (
    <>
      <form className="card form" onSubmit={save}>
        <h3>Costes</h3>
        {form.lines.length === 0 && <p className="muted">Aún no hay costes. Añade el primero.</p>}
        {form.lines.map((l, n) => (
          <div className="form-row" key={n}>
            <label className="con-ayuda" aria-description="Qué cuesta: por ejemplo, «Consultor sénior, 120 h» o «Licencias de software»."><Ayuda texto="Qué cuesta: por ejemplo, «Consultor sénior, 120 h» o «Licencias de software»." />
              Concepto
              <input className="usa-input" value={l.concept} required maxLength={200} onChange={(e) => setLine(n, { concept: e.target.value })} />
            </label>
            <label className="con-ayuda" aria-description="Categoría del coste. Sirve para ver cuánto pesa cada tipo en el coste total."><Ayuda texto="Categoría del coste. Sirve para ver cuánto pesa cada tipo en el coste total." />
              Tipo
              <select className="usa-select" value={l.category} onChange={(e) => setLine(n, { category: e.target.value })}>
                {Object.entries(CATEGORIAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </label>
            <label className="con-ayuda" aria-description="Coste total de esta línea, en euros, sin margen."><Ayuda texto="Coste total de esta línea, en euros, sin margen." />
              Importe (€)
              <input className="usa-input" type="number" min="0" step="0.01" required value={l.amount} onChange={(e) => setLine(n, { amount: e.target.value })} />
            </label>
            <button type="button" className="usa-button usa-button--outline" onClick={() => setForm({ ...form, lines: form.lines.filter((_, k) => k !== n) })}>
              Quitar
            </button>
          </div>
        ))}
        <button type="button" className="usa-button usa-button--outline" onClick={() => setForm({ ...form, lines: [...form.lines, { concept: "", category: "personal", amount: "" }] })}>
          Añadir coste
        </button>
        <h3>Precio y márgenes</h3>
        <div className="form-row">
          <label className="con-ayuda" aria-description="Precio al que piensas ofertar. Con él se calculan el margen, los escenarios y el veredicto. Es independiente del importe ofertado del estado de la oferta."><Ayuda texto="Precio al que piensas ofertar. Con él se calculan el margen, los escenarios y el veredicto. Es independiente del importe ofertado del estado de la oferta." />Precio de la oferta (€)
            <input className="usa-input" type="number" min="0" step="0.01" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} />
          </label>
          <label className="con-ayuda" aria-description="Colchón para sobrecostes, como porcentaje de los costes directos. Se suma al coste total."><Ayuda texto="Colchón para sobrecostes, como porcentaje de los costes directos. Se suma al coste total." />Imprevistos (% sobre costes)
            <input className="usa-input" type="number" min="0" max="100" step="0.1" value={form.contingency} onChange={(e) => setForm({ ...form, contingency: e.target.value })} />
          </label>
          <label className="con-ayuda" aria-description="Margen que quieres conseguir sobre el precio. Con margen igual o superior, el veredicto es «Viable» y se calcula el precio necesario para alcanzarlo."><Ayuda texto="Margen que quieres conseguir sobre el precio. Con margen igual o superior, el veredicto es «Viable» y se calcula el precio necesario para alcanzarlo." />Margen objetivo (%)
            <input className="usa-input" type="number" min="0" max="99" step="0.1" value={form.target} onChange={(e) => setForm({ ...form, target: e.target.value })} />
          </label>
          <label className="con-ayuda" aria-description="Margen por debajo del cual la oferta no compensa. Entre el mínimo y el objetivo, el veredicto es «Ajustada»; por debajo del mínimo, «No viable». No puede superar al objetivo."><Ayuda texto="Margen por debajo del cual la oferta no compensa. Entre el mínimo y el objetivo, el veredicto es «Ajustada»; por debajo del mínimo, «No viable». No puede superar al objetivo." />Margen mínimo (%)
            <input className="usa-input" type="number" min="0" max="99" step="0.1" value={form.min} onChange={(e) => setForm({ ...form, min: e.target.value })} />
          </label>
        </div>
        <button className="usa-button" type="submit" disabled={action.busy}>Guardar y calcular</button>
      </form>
      <ErrorBanner error={action.error ?? eco.error} />

      <div className="card" aria-label="Resultado económico">
        <p>
          Veredicto: <Veredicto v={r.verdict} />
          {out.mandatory_gaps > 0 && (
            <span className="muted"> · Ojo: hay {out.mandatory_gaps} brecha(s) en requisitos obligatorios; cubrirlas puede añadir costes no incluidos aquí.</span>
          )}
        </p>
        <ul className="list">
          <li>Costes directos: <strong>{eur(r.direct_cost)}</strong></li>
          <li>Imprevistos: <strong>{eur(r.contingency)}</strong></li>
          <li>Coste total: <strong>{eur(r.total_cost)}</strong></li>
          {r.margin !== null && <li>Margen: <strong>{eur(r.margin)}</strong> ({r.margin_pct} % del precio)</li>}
          <li>Precio para lograr el margen objetivo: <strong>{eur(r.price_for_target_margin)}</strong></li>
        </ul>
        {r.scenarios.length > 0 && (
          <table className="usa-table usa-table--borderless">
            <caption>Escenarios</caption>
            <thead><tr><th>Escenario</th><th>Coste</th><th>Precio</th><th>Margen</th><th>Veredicto</th></tr></thead>
            <tbody>
              {r.scenarios.map((s) => (
                <tr key={s.name}>
                  <td>{s.name}</td><td>{eur(s.cost)}</td><td>{eur(s.price)}</td>
                  <td>{eur(s.margin)} ({s.margin_pct} %)</td><td><Veredicto v={s.verdict} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="muted">Estos cálculos los hace el programa con los datos que has escrito; la IA no interviene.</p>
      </div>
    </>
  );
}
