export function ErrorBanner({ error }) {
  if (!error) return null;
  return (
    <div className="usa-alert usa-alert--error usa-alert--slim" role="alert">
      <div className="usa-alert__body">
        <p className="usa-alert__text">{error.message}</p>
      </div>
    </div>
  );
}

export function Loading({ text = "Cargando…" }) {
  return (
    <p className="muted" role="status">
      {text}
    </p>
  );
}
