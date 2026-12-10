import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "./Feedback.jsx";

export const ESTADOS = {
  en_preparacion: "En preparación",
  presentada: "Presentada",
  ganada: "Ganada",
  perdida: "Perdida",
  descartada: "Descartada",
};

/** Estado y resultado de la oferta: lo anota una persona y alimenta el histórico del cliente. */
export default function ResultadoOferta({ oppId }) {
  const result = useFetch(() => api.getResult(oppId), [oppId]);
  const action = useAction();
  const [form, setForm] = useState({ status: "en_preparacion", amount: "", notes: "" });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (result.data) {
      setForm({ status: result.data.status, amount: result.data.amount ?? "", notes: result.data.notes });
    }
  }, [result.data]);

  async function save(e) {
    e.preventDefault();
    const out = await action.run(() =>
      api.saveResult(oppId, {
        status: form.status,
        amount: form.amount === "" ? null : Number(form.amount),
        notes: form.notes,
      })
    );
    setSaved(Boolean(out));
  }

  if (result.loading) return <Loading />;
  return (
    <form className="card form" onSubmit={save}>
      <div className="form-row">
        <label>
          Estado de la oferta
          <select className="usa-select" value={form.status} onChange={(e) => { setSaved(false); setForm({ ...form, status: e.target.value }); }}>
            {Object.entries(ESTADOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>
          Importe ofertado (€)
          <input className="usa-input" type="number" min="0" step="0.01" value={form.amount} onChange={(e) => { setSaved(false); setForm({ ...form, amount: e.target.value }); }} />
        </label>
      </div>
      <label>
        Notas (motivo del resultado, lecciones aprendidas)
        <textarea className="usa-textarea" rows={3} maxLength={5000} value={form.notes} onChange={(e) => { setSaved(false); setForm({ ...form, notes: e.target.value }); }} />
      </label>
      <button className="usa-button" type="submit" disabled={action.busy}>Guardar estado</button>
      {saved && <span role="status" className="muted"> Guardado.</span>}
      <ErrorBanner error={action.error ?? result.error} />
    </form>
  );
}
