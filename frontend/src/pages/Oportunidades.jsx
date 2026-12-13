import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import Ayuda from "../components/Ayuda.jsx";

export default function Oportunidades() {
  const { data, error, loading, reload } = useFetch(() => api.listOpportunities());
  const [name, setName] = useState("");
  const [client, setClient] = useState("");
  const action = useAction();

  async function create(e) {
    e.preventDefault();
    const ok = await action.run(() =>
      api.createOpportunity({ name: name.trim(), client: client.trim() || null })
    );
    if (ok) {
      setName("");
      setClient("");
      reload();
    }
  }

  return (
    <>
      <h1>Oportunidades</h1>
      <form className="card form-row" onSubmit={create}>
        <label className="con-ayuda" aria-description="Nombre con el que reconocerás esta oportunidad en la lista, por ejemplo el título de la licitación."><Ayuda texto="Nombre con el que reconocerás esta oportunidad en la lista, por ejemplo el título de la licitación." />
          Nombre
          <input className="usa-input" value={name} onChange={(e) => setName(e.target.value)} required maxLength={200} />
        </label>
        <label className="con-ayuda" aria-description="Organismo o empresa que convoca. Si dos oportunidades tienen el mismo cliente (sin distinguir mayúsculas), se muestra su histórico y la tasa de éxito."><Ayuda texto="Organismo o empresa que convoca. Si dos oportunidades tienen el mismo cliente (sin distinguir mayúsculas), se muestra su histórico y la tasa de éxito." />
          Cliente (opcional)
          <input className="usa-input" value={client} onChange={(e) => setClient(e.target.value)} maxLength={200} />
        </label>
        <button className="usa-button" type="submit" disabled={action.busy || !name.trim()}>
          Crear oportunidad
        </button>
      </form>
      <ErrorBanner error={action.error} />
      <ErrorBanner error={error} />
      {loading && <Loading />}
      {data && data.length === 0 && <p className="muted">Aún no hay oportunidades. Crea la primera.</p>}
      {data && data.length > 0 && (
        <ul className="list">
          {data.map((o) => (
            <li key={o.id}>
              <Link to={`/oportunidades/${o.id}`}>{o.name}</Link>
              {o.client && <span className="muted"> · {o.client}</span>}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
