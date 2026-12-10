import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "./Feedback.jsx";
import { ESTADOS } from "./ResultadoOferta.jsx";

const eur = (n) => new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" }).format(n);
const CLASE = { ganada: "ok", perdida: "bad", presentada: "warn", en_preparacion: "none", descartada: "none" };

/** Ofertas anteriores al mismo cliente, con su resultado y los textos que se pueden reutilizar. */
export default function HistoricoCliente({ oppId }) {
  const history = useFetch(() => api.getHistory(oppId), [oppId]);
  const action = useAction();
  const [texts, setTexts] = useState(null); // { id, name, list }

  if (history.loading) return <Loading />;
  if (history.error) return <ErrorBanner error={history.error} />;
  const { client, stats, items } = history.data;
  if (!client) return <p className="muted">Indica el cliente de la oportunidad para ver su histórico.</p>;
  if (items.length === 0) return <p className="muted">No hay ofertas anteriores para {client}.</p>;

  async function show(item) {
    const list = await action.run(() => api.getOfferTexts(item.opportunity_id));
    if (list) setTexts({ id: item.opportunity_id, name: item.name, list });
  }

  return (
    <>
      <p>
        <strong>{stats.total}</strong> oferta(s) anterior(es) para {client} · ganadas: <strong>{stats.ganadas}</strong> · perdidas:{" "}
        <strong>{stats.perdidas}</strong> ·{" "}
        {stats.success_rate === null ? "tasa de éxito: sin ofertas decididas" : <>tasa de éxito: <strong>{stats.success_rate} %</strong></>}
      </p>
      <ul className="list">
        {items.map((i) => (
          <li key={i.opportunity_id}>
            <div className="list-row">
              <span>
                <Link to={`/oportunidades/${i.opportunity_id}`}>{i.name}</Link>{" "}
                <span className={`chip chip-${CLASE[i.status]}`}>{ESTADOS[i.status]}</span>
                {i.amount !== null && <span className="muted"> · {eur(i.amount)}</span>}
                {i.notes && <><br /><span className="muted">{i.notes}</span></>}
              </span>
              {i.reusable_texts > 0 && (
                <button className="usa-button usa-button--outline" type="button" disabled={action.busy} onClick={() => show(i)}>
                  Ver textos reutilizables ({i.reusable_texts})
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
      <ErrorBanner error={action.error} />
      {texts && (
        <div className="card" aria-label={`Textos de ${texts.name}`}>
          <h3>Textos de «{texts.name}»</h3>
          <p className="muted">Borradores de una oferta anterior: revísalos y adáptalos antes de usarlos.</p>
          {texts.list.map((t, n) => (
            <div key={n}>
              <p><strong>{t.code ? `${t.code} · ` : ""}{t.requirement}</strong>{t.human_modified && <span className="muted"> (editado por una persona)</span>}</p>
              <p style={{ whiteSpace: "pre-wrap" }}>{t.offer_text}</p>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
