import Accordion from "../components/Accordion.jsx";
import Icon from "../components/Icon.jsx";
import { useState } from "react";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import Ayuda from "../components/Ayuda.jsx";

const CATEGORIES = {
  metodologia: "Metodología",
  servicio: "Servicio",
  referencia: "Referencia",
  perfil: "Perfil",
  certificacion: "Certificación",
  otro: "Otro",
};

export default function Conocimiento() {
  const docs = useFetch(() => api.listKnowledge());
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("otro");
  const [file, setFile] = useState(null);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState(null);
  const upload = useAction();
  const search = useAction();
  const remove = useAction();

  async function submitUpload(e) {
    e.preventDefault();
    if (!file) return;
    const ok = await upload.run(() => api.uploadKnowledge(file, { title: title.trim(), category }));
    if (ok) {
      setTitle("");
      setFile(null);
      e.target.reset();
      docs.reload();
    }
  }

  async function submitSearch(e) {
    e.preventDefault();
    const result = await search.run(() => api.searchKnowledge(query.trim()));
    if (result) setHits(result);
  }

  async function del(doc) {
    if (!window.confirm(`¿Borrar «${doc.title}» y sus fragmentos?`)) return;
    if ((await remove.run(() => api.deleteKnowledge(doc.id))) !== undefined) docs.reload();
  }

  return (
    <>
      <h1>Conocimiento corporativo</h1>
      <p className="muted">Documentos de la empresa (metodologías, servicios, referencias, perfiles, certificaciones). Se usan para contrastar los requisitos de los pliegos.</p>

      <form className="card form-row" onSubmit={submitUpload}>
        <label className="con-ayuda" aria-description="Documento de la empresa (metodologías, servicios, referencias, perfiles, certificaciones). Se divide en fragmentos y se indexa en el servidor; la IA solo ve los fragmentos relevantes."><Ayuda texto="Documento de la empresa (metodologías, servicios, referencias, perfiles, certificaciones). Se divide en fragmentos y se indexa en el servidor; la IA solo ve los fragmentos relevantes." />
          Archivo (PDF, Word, Excel, PowerPoint, .txt o .md)
          <input type="file" accept=".pdf,.txt,.md" onChange={(e) => setFile(e.target.files[0] ?? null)} required />
        </label>
        <label className="con-ayuda" aria-description="Nombre para reconocer el documento. Si lo dejas vacío se usa el nombre del archivo."><Ayuda texto="Nombre para reconocer el documento. Si lo dejas vacío se usa el nombre del archivo." />
          Título (opcional)
          <input className="usa-input" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} />
        </label>
        <label className="con-ayuda" aria-description="Tipo de documento corporativo. Sirve para clasificarlo y filtrar."><Ayuda texto="Tipo de documento corporativo. Sirve para clasificarlo y filtrar." />
          Categoría
          <select className="usa-select" value={category} onChange={(e) => setCategory(e.target.value)}>
            {Object.entries(CATEGORIES).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <button className="usa-button" type="submit" disabled={upload.busy || !file}>
          <Icon name="file_upload" size={2} /> Subir
        </button>
      </form>
      {upload.busy && <Loading text="Subiendo y calculando vectores (la primera vez descarga el modelo, puede tardar)…" />}
      <ErrorBanner error={upload.error} />
      <ErrorBanner error={docs.error} />
      <ErrorBanner error={remove.error} />

      <h2>Documentos</h2>
      {docs.loading && <Loading />}
      {docs.data && docs.data.length === 0 && <p className="muted">Aún no hay documentos de conocimiento.</p>}
      {docs.data && docs.data.length > 0 && (
        <Accordion title={<><Icon name="folder" size={2} /> Documentos de conocimiento ({docs.data.length})</>} headingLevel={3}>
        <ul className="list">
          {docs.data.map((d) => (
            <li key={d.id} className="list-row">
              <span>
                <strong>{d.title}</strong>
                <span className="muted">
                  {" "}
                  · {CATEGORIES[d.category] ?? d.category} · {d.chunk_count} fragmentos
                </span>
              </span>
              <button className="usa-button usa-button--unstyled" onClick={() => del(d)} disabled={remove.busy}>
                <Icon name="delete" size={2} /> Borrar
              </button>
            </li>
          ))}
        </ul>
        </Accordion>
      )}

      <h2>Búsqueda por significado</h2>
      <form className="card form-row" onSubmit={submitSearch}>
        <label className="grow con-ayuda" aria-description="Búsqueda por significado, no por palabras exactas. Importa el orden de los resultados, no el porcentaje."><Ayuda texto="Búsqueda por significado, no por palabras exactas. Importa el orden de los resultados, no el porcentaje." />
          ¿Qué quieres saber de la empresa?
          <input className="usa-input" value={query} onChange={(e) => setQuery(e.target.value)} minLength={2} required placeholder="p. ej. experiencia en gestión documental" />
        </label>
        <button className="usa-button" type="submit" disabled={search.busy || query.trim().length < 2}>
          <Icon name="search" size={2} /> Buscar
        </button>
      </form>
      {search.busy && <Loading text="Buscando…" />}
      <ErrorBanner error={search.error} />
      {hits && hits.length === 0 && <p className="muted">Sin resultados. ¿Has subido documentos?</p>}
      {hits && hits.length > 0 && (
        <ul className="req-list">
          {hits.map((h) => (
            <li key={h.chunk_id} className="card">
              <div className="req-head">
                <strong>{h.document_title}</strong>
                <span className="tag">{CATEGORIES[h.category] ?? h.category}</span>
                <span className="tag">Similitud {(h.score * 100).toFixed(0)} %</span>
              </div>
              <p>{h.text}</p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
