export function ErrorBanner({ error }) {
  if (!error) return null;
  return (
    <div className="banner banner-error" role="alert">
      {error.message}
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
