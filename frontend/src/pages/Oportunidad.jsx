import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import HistoricoCliente from "../components/HistoricoCliente.jsx";
import ResultadoOferta from "../components/ResultadoOferta.jsx";
import ViabilidadEconomica from "../components/ViabilidadEconomica.jsx";
import Ayuda from "../components/Ayuda.jsx";

export default function Oportunidad() {
  const { id } = useParams();
  const navigate = useNavigate();
  const opp = useFetch(() => api.getOpportunity(id), [id]);
  const docs = useFetch(() => api.listDocuments(id), [id]);
  const action = useAction();

  async function onFile(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    const doc = await action.run(() => api.uploadDocument(id, file));
    if (doc) navigate(`/documentos/${doc.id}`);
  }

  if (opp.loading) return <Loading />;
  if (opp.error) return <ErrorBanner error={opp.error} />;

  return (
    <>
      <p>
        <Link to="/">← Oportunidades</Link>
      </p>
      <h1>{opp.data.name}</h1>
      {opp.data.client && <p className="muted">Cliente: {opp.data.client}</p>}

      <h2>Pliegos y documentos</h2>
      <div className="card">
        <label className="con-ayuda" aria-description="Documento del cliente con las condiciones de la licitación. Al subirlo se lee su texto y se abre su página, donde se extraen y contrastan los requisitos."><Ayuda texto="Documento del cliente con las condiciones de la licitación. Al subirlo se lee su texto y se abre su página, donde se extraen y contrastan los requisitos." />
          Subir un pliego (PDF, Word, Excel o PowerPoint)
          <input type="file" accept="application/pdf,.pdf" onChange={onFile} disabled={action.busy} />
        </label>
        {action.busy && <Loading text="Subiendo y leyendo el documento…" />}
      </div>
      <ErrorBanner error={action.error} />
      <ErrorBanner error={docs.error} />
      {docs.data && docs.data.length === 0 && <p className="muted">Todavía no hay documentos.</p>}
      {docs.data && docs.data.length > 0 && (
        <p className="muted">Pulsa el nombre de un pliego para abrirlo y extraer sus requisitos, contrastarlos y proponer mejoras.</p>
      )}
      {docs.data && docs.data.length > 0 && (
        <ul className="list">
          {docs.data.map((d) => (
            <li key={d.id}>
              <Link to={`/documentos/${d.id}`}>{d.filename}</Link>
              <span className="muted"> · {d.page_count} páginas</span>
            </li>
          ))}
        </ul>
      )}

      <h2>Estado de la oferta</h2>
      <ResultadoOferta oppId={id} />

      <h2>Histórico del cliente</h2>
      <p className="muted">Aquí aparecen las demás oportunidades de este cliente, no la actual.</p>
      <HistoricoCliente oppId={id} />

      <h2>Viabilidad económica</h2>
      <ViabilidadEconomica oppId={id} />
    </>
  );
}
