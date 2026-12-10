import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import StatusChip, { STATUS_OPTIONS, statusText } from "../components/StatusChip.jsx";
import SummaryBar from "../components/SummaryBar.jsx";

const CATEGORY = {
  tecnico: "Técnico",
  economico: "Económico",
  administrativo: "Administrativo",
  equipo: "Equipo",
  entregable: "Entregable",
  plazo: "Plazo",
  informativo: "Informativo (no se contrasta)",
  criterio_valoracion: "Criterio de valoración",
  otro: "Otro",
};

export default function Documento() {
  const { id } = useParams();
  const doc = useFetch(() => api.getDocument(id), [id]);
  const reqs = useFetch(() => api.listRequirements(id), [id]);
  const assessments = useFetch(() => api.listAssessments(id), [id]);
  const summary = useFetch(() => api.assessmentSummary(id), [id]);
  const action = useAction();
  const [statusFilter, setStatusFilter] = useState("todos");
  const [onlyMandatory, setOnlyMandatory] = useState(false);

  const requirements = reqs.data ?? [];
  const assessmentByReq = new Map(
    (assessments.data ?? []).filter((r) => r.assessment).map((r) => [r.requirement.id, r.assessment])
  );
  const hasAssessments = assessmentByReq.size > 0;
  const active = requirements.filter((r) => r.review_status !== "rejected");

  function statusOf(r) {
    if (r.category === "informativo") return "informativo";
    return assessmentByReq.get(r.id)?.status ?? "sin_evaluar";
  }
  const visible = requirements.filter(
    (r) => (statusFilter === "todos" || statusOf(r) === statusFilter) && (!onlyMandatory || r.mandatory)
  );

  function reloadAll() {
    reqs.reload();
    assessments.reload();
    summary.reload();
  }

  async function extract() {
    const replace = requirements.length > 0;
    if (replace && !window.confirm("Ya hay requisitos. Se sustituirán por una nueva extracción y se perderán las revisiones y el contraste. ¿Continuar?")) return;
    if (await action.run(() => api.extractRequirements(id, replace))) reloadAll();
  }

  async function assess() {
    if (hasAssessments && !window.confirm("Ya hay un contraste. Se repetirá y se perderán tus correcciones. ¿Continuar?")) return;
    if (await action.run(() => api.assessRequirements(id, hasAssessments))) reloadAll();
  }

  async function review(reqId, review_status) {
    if (await action.run(() => api.updateRequirement(reqId, { review_status }))) reloadAll();
  }

  async function changeStatus(assessmentId, status) {
    if (await action.run(() => api.updateAssessment(assessmentId, { status }))) reloadAll();
  }

  if (doc.loading) return <Loading />;
  if (doc.error) return <ErrorBanner error={doc.error} />;

  return (
    <>
      <p>
        <Link to={`/oportunidades/${doc.data.opportunity_id}`}>← Oportunidad</Link>
      </p>
      <h1>{doc.data.filename}</h1>
      <p className="muted">
        {doc.data.page_count > 0 ? `${doc.data.page_count} páginas · ` : ""}{doc.data.text ? `${doc.data.text.length.toLocaleString("es-ES")} caracteres de texto` : "sin texto (¿PDF escaneado?)"}
      </p>

      <div className="actions">
        <button onClick={extract} disabled={action.busy || !doc.data.text}>
          {requirements.length ? "Volver a extraer requisitos" : "Extraer requisitos con IA"}
        </button>
        <button onClick={assess} disabled={action.busy || active.length === 0}>
          {hasAssessments ? "Repetir contraste" : "Contrastar con el conocimiento"}
        </button>
        {action.busy && <Loading text="Trabajando con la IA… puede tardar un minuto." />}
      </div>
      <ErrorBanner error={action.error} />
      <ErrorBanner error={reqs.error} />

      <SummaryBar summary={summary.data} />

      <h2>Requisitos ({requirements.length})</h2>
      {reqs.loading && <Loading />}
      {!reqs.loading && requirements.length === 0 && (
        <p className="muted">Aún no se han extraído requisitos. Pulsa «Extraer requisitos con IA».</p>
      )}
      {requirements.length > 0 && (
        <p className="muted">
          La IA propone y tú decides: acepta, rechaza o corrige cada requisito. Los rechazados no cuentan en el contraste.
        </p>
      )}
      {requirements.length > 0 && (
        <div className="actions filters">
          <label>
            Estado{" "}
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="todos">Todos</option>
              <option value="brecha">Brecha</option>
              <option value="parcial">Parcial</option>
              <option value="cumple">Cumple</option>
              <option value="sin_evaluar">Sin evaluar</option>
              <option value="informativo">Informativo</option>
            </select>
          </label>
          <label>
            <input type="checkbox" checked={onlyMandatory} onChange={(e) => setOnlyMandatory(e.target.checked)} /> Solo obligatorios
          </label>
          <span className="muted">Mostrando {visible.length} de {requirements.length}</span>
          <button className="secondary" disabled={action.busy} onClick={() => action.run(() => api.downloadExport(id))}>
            Descargar Excel
          </button>
        </div>
      )}
      <ul className="req-list">
        {visible.map((r) => (
          <RequirementItem
            key={r.id}
            req={r}
            assessment={assessmentByReq.get(r.id)}
            disabled={action.busy}
            onReview={review}
            onStatus={changeStatus}
          />
        ))}
      </ul>
    </>
  );
}

function RequirementItem({ req, assessment, disabled, onReview, onStatus }) {
  const rejected = req.review_status === "rejected";
  return (
    <li className={`card req ${rejected ? "req-rejected" : ""}`}>
      <div className="req-head">
        <span className="tag">{CATEGORY[req.category] ?? req.category}</span>
        <span className="tag">{req.mandatory ? "Obligatorio" : "Opcional"}</span>
        {req.code && <span className="tag">{req.code}</span>}
        {req.review_status === "accepted" && <span className="tag tag-ok">Aceptado</span>}
        {rejected && <span className="tag tag-bad">Rechazado</span>}
        {!req.quote_verified && <span className="tag tag-warn">⚠ Cita no encontrada en el pliego</span>}
      </div>
      <p className="req-text">{req.text}</p>

      <details>
        <summary>Cita literal del pliego</summary>
        <blockquote>{req.source_quote || "—"}</blockquote>
      </details>

      <div className="req-actions">
        <button className="secondary" disabled={disabled || req.review_status === "accepted"} onClick={() => onReview(req.id, "accepted")}>
          Aceptar
        </button>
        <button className="secondary" disabled={disabled || rejected} onClick={() => onReview(req.id, "rejected")}>
          Rechazar
        </button>
        {req.review_status !== "pending" && (
          <button className="link" disabled={disabled} onClick={() => onReview(req.id, "pending")}>
            Dejar pendiente
          </button>
        )}
      </div>

      {assessment && !rejected && (
        <div className="assessment">
          <div className="assessment-head">
            <StatusChip status={assessment.status} />
            {assessment.human_modified && <span className="tag">Corregido por una persona</span>}
            <label className="inline">
              Cambiar a
              <select
                value={assessment.status}
                disabled={disabled}
                onChange={(e) => onStatus(assessment.id, e.target.value)}
                aria-label={`Cambiar el estado del requisito ${req.code ?? req.id}`}
              >
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>
                    {statusText(s)}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <p>{assessment.justification}</p>
          {assessment.evidence.length > 0 ? (
            <details>
              <summary>Evidencias ({assessment.evidence.length})</summary>
              <ul className="evidence">
                {assessment.evidence.map((e) => (
                  <li key={e.chunk_id}>
                    <strong>{e.document_title}</strong>
                    <p>{e.text}</p>
                  </li>
                ))}
              </ul>
            </details>
          ) : (
            <p className="muted">Sin evidencias en el conocimiento corporativo.</p>
          )}
        </div>
      )}
    </li>
  );
}
