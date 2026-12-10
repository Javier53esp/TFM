import StatusChip from "./StatusChip.jsx";

export default function SummaryBar({ summary }) {
  if (!summary || summary.total === 0) return null;
  const parts = ["cumple", "parcial", "brecha", "sin_evaluar"];
  return (
    <section className="card" aria-label="Resumen del contraste">
      <div className="bar" aria-hidden="true">
        {parts.map((p) =>
          summary[p] > 0 ? (
            <div key={p} className={`bar-part bar-${p}`} style={{ flexGrow: summary[p] }} />
          ) : null
        )}
      </div>
      <div className="summary-chips">
        {parts.map((p) => (
          <span key={p}>
            <StatusChip status={p} /> <strong>{summary[p]}</strong>
          </span>
        ))}
        <span className="muted">
          de {summary.total} requisitos evaluables
          {summary.informativos > 0 && ` (+${summary.informativos} informativos, no se contrastan)`}
        </span>
      </div>
      {summary.brechas_obligatorias > 0 && (
        <p className="warn-text">
          ⚠ {summary.brechas_obligatorias} requisito(s) obligatorio(s) con brecha.
        </p>
      )}
    </section>
  );
}
