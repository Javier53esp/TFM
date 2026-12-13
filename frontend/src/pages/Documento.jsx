import Icon from "../components/Icon.jsx";
import Accordion from "../components/Accordion.jsx";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAction, useFetch } from "../hooks.js";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import StatusChip, { STATUS_OPTIONS, statusText } from "../components/StatusChip.jsx";
import SummaryBar from "../components/SummaryBar.jsx";
import Ayuda from "../components/Ayuda.jsx";

const KIND = {
  aportar_evidencia: "Aportar evidencia",
  comprometer_en_oferta: "Comprometerse en la oferta",
  alianza_o_subcontratacion: "Alianza o subcontratación",
  incorporar_recurso: "Incorporar un recurso",
  riesgo_sin_solucion: "Riesgo sin solución clara",
};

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
  const improvements = useFetch(() => api.getImprovements(id), [id]);
  const action = useAction();
  const [statusFilter, setStatusFilter] = useState("todos");
  const [onlyMandatory, setOnlyMandatory] = useState(false);

  const requirements = reqs.data ?? [];
  const assessmentByReq = new Map(
    (assessments.data ?? []).filter((r) => r.assessment).map((r) => [r.requirement.id, r.assessment])
  );
  const hasAssessments = assessmentByReq.size > 0;
  const recByReq = new Map((improvements.data?.recommendations ?? []).map((r) => [r.requirement_id, r]));
  const hasImprovements = Boolean(improvements.data?.review);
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
    improvements.reload();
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

  async function improve() {
    if (hasImprovements && !window.confirm("Ya hay una propuesta de mejoras. Se repetirá y se perderán tus ediciones. ¿Continuar?")) return;
    if (await action.run(() => api.proposeImprovements(id, hasImprovements))) improvements.reload();
  }

  async function editRecommendation(recId, data) {
    if (await action.run(() => api.updateRecommendation(recId, data))) improvements.reload();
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
        <button className="usa-button" onClick={extract} disabled={action.busy || !doc.data.text}>
          {requirements.length ? "Volver a extraer requisitos" : "Extraer requisitos con IA"}
        </button>
        <button className="usa-button" onClick={assess} disabled={action.busy || active.length === 0}>
          {hasAssessments ? "Repetir contraste" : "Contrastar con el conocimiento"}
        </button>
        <button className="usa-button" onClick={improve} disabled={action.busy || !hasAssessments}>
          {hasImprovements ? "Repetir propuesta de mejoras" : "Proponer mejoras de la oferta"}
        </button>
        {action.busy && <Loading text="Trabajando con la IA… puede tardar un minuto." />}
      </div>
      <ErrorBanner error={action.error} />
      <ErrorBanner error={reqs.error} />

      <SummaryBar summary={summary.data} />
      {improvements.data?.review && <ReviewCard review={improvements.data.review} />}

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
          <label className="con-ayuda" aria-description="Filtra los requisitos por el resultado del contraste: Brecha, Parcial, Cumple, Sin evaluar o Informativo."><Ayuda texto="Filtra los requisitos por el resultado del contraste: Brecha, Parcial, Cumple, Sin evaluar o Informativo." />
            Estado{" "}
            <select className="usa-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="todos">Todos</option>
              <option value="brecha">Brecha</option>
              <option value="parcial">Parcial</option>
              <option value="cumple">Cumple</option>
              <option value="sin_evaluar">Sin evaluar</option>
              <option value="informativo">Informativo</option>
            </select>
          </label>
          <label className="con-ayuda" aria-description="Muestra solo los requisitos marcados como obligatorios, que son los que más pesan en la decisión de presentarse."><Ayuda texto="Muestra solo los requisitos marcados como obligatorios, que son los que más pesan en la decisión de presentarse." />
            <input type="checkbox" checked={onlyMandatory} onChange={(e) => setOnlyMandatory(e.target.checked)} /> Solo obligatorios
          </label>
          <span className="muted">Mostrando {visible.length} de {requirements.length}</span>
          <button className="usa-button usa-button--outline" disabled={action.busy} onClick={() => action.run(() => api.downloadExport(id))}>
            <Icon name="file_download" size={2} /> Descargar Excel
          </button>
        </div>
      )}
      <ul className="req-list">
        {visible.map((r) => (
          <RequirementItem
            key={r.id}
            req={r}
            assessment={assessmentByReq.get(r.id)}
            recommendation={recByReq.get(r.id)}
            onEditRecommendation={editRecommendation}
            disabled={action.busy}
            onReview={review}
            onStatus={changeStatus}
          />
        ))}
      </ul>
    </>
  );
}

function ReviewCard({ review }) {
  return (
    <section className="card review" aria-label="Revisión global de la oferta">
      <h2>Revisión global de la oferta</h2>
      <p className="muted">Borrador generado por IA: revísalo antes de usarlo.</p>
      <p>{review.summary}</p>
      {review.inconsistencies.length > 0 && (
        <>
          <h3>Posibles incoherencias</h3>
          <ul>{review.inconsistencies.map((t, i) => <li key={i}>{t}</li>)}</ul>
        </>
      )}
      {review.differentials.length > 0 && (
        <>
          <h3>Posibles elementos diferenciales</h3>
          <ul>{review.differentials.map((t, i) => <li key={i}>{t}</li>)}</ul>
        </>
      )}
    </section>
  );
}

function Recommendation({ rec, disabled, onEdit }) {
  const [editing, setEditing] = useState(false);
  const [action, setAction] = useState(rec.action);
  const [offerText, setOfferText] = useState(rec.offer_text);

  async function save() {
    await onEdit(rec.id, { action, offer_text: offerText });
    setEditing(false);
  }

  return (
    <div className="recommendation">
      <div className="assessment-head">
        <strong>Mejora propuesta</strong>
        <span className="tag">{KIND[rec.kind] ?? rec.kind}</span>
        <span className={`tag ${rec.risk === "alto" ? "tag-bad" : rec.risk === "medio" ? "tag-warn" : ""}`}>
          Riesgo {rec.risk}
        </span>
        {rec.human_modified && <span className="tag">Editada por una persona</span>}
      </div>
      {editing ? (
        <>
          <label className="block con-ayuda" aria-description="Qué hay que hacer para cubrir la brecha (por ejemplo, subcontratar o certificarse). Es una propuesta de la IA; edítala y queda marcada como editada."><Ayuda texto="Qué hay que hacer para cubrir la brecha (por ejemplo, subcontratar o certificarse). Es una propuesta de la IA; edítala y queda marcada como editada." />
            Acción recomendada
            <textarea className="usa-textarea" rows={3} value={action} onChange={(e) => setAction(e.target.value)} />
          </label>
          <label className="block con-ayuda" aria-description="Texto propuesto para la oferta. Lo que no consta en el conocimiento aparece como [COMPLETAR: …] para que lo rellenes tú."><Ayuda texto="Texto propuesto para la oferta. Lo que no consta en el conocimiento aparece como [COMPLETAR: …] para que lo rellenes tú." />
            Borrador de texto para la oferta
            <textarea className="usa-textarea" rows={6} value={offerText} onChange={(e) => setOfferText(e.target.value)} />
          </label>
          <div className="req-actions">
            <button className="usa-button" disabled={disabled} onClick={save}>Guardar</button>
            <button className="usa-button usa-button--unstyled" onClick={() => setEditing(false)}>Cancelar</button>
          </div>
        </>
      ) : (
        <>
          <p>{rec.action}</p>
          {rec.offer_text && (
            <Accordion title={<>Borrador de texto para la oferta</>}>
              <blockquote>{rec.offer_text}</blockquote>
            </Accordion>
          )}
          <button className="usa-button usa-button--unstyled" disabled={disabled} onClick={() => setEditing(true)}>Editar</button>
        </>
      )}
    </div>
  );
}

function RequirementItem({ req, assessment, recommendation, onEditRecommendation, disabled, onReview, onStatus }) {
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

      <Accordion title={<>Cita literal del pliego</>}>
        <blockquote>{req.source_quote || "—"}</blockquote>
      </Accordion>

      <div className="req-actions">
        <button className="usa-button usa-button--outline" disabled={disabled || req.review_status === "accepted"} onClick={() => onReview(req.id, "accepted")}>
          Aceptar
        </button>
        <button className="usa-button usa-button--outline" disabled={disabled || rejected} onClick={() => onReview(req.id, "rejected")}>
          Rechazar
        </button>
        {req.review_status !== "pending" && (
          <button className="usa-button usa-button--unstyled" disabled={disabled} onClick={() => onReview(req.id, "pending")}>
            Dejar pendiente
          </button>
        )}
      </div>

      {assessment && !rejected && (
        <div className="assessment">
          <div className="assessment-head">
            <StatusChip status={assessment.status} />
            {assessment.human_modified && <span className="tag">Corregido por una persona</span>}
            <label className="inline con-ayuda" aria-description="Corrige el veredicto de la IA para este requisito. Queda marcado como corregido por una persona."><Ayuda texto="Corrige el veredicto de la IA para este requisito. Queda marcado como corregido por una persona." />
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
            <Accordion title={<>Evidencias ({assessment.evidence.length})</>}>
              <ul className="evidence">
                {assessment.evidence.map((e) => (
                  <li key={e.chunk_id}>
                    <strong>{e.document_title}</strong>
                    <p>{e.text}</p>
                  </li>
                ))}
              </ul>
            </Accordion>
          ) : (
            <p className="muted">Sin evidencias en el conocimiento corporativo.</p>
          )}
          {recommendation && <Recommendation rec={recommendation} disabled={disabled} onEdit={onEditRecommendation} />}
        </div>
      )}
    </li>
  );
}
