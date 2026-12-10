// El estado se muestra con texto y símbolo además del color (accesible para daltónicos).
const LABELS = {
  cumple: { text: "Cumple", icon: "✓", cls: "ok" },
  parcial: { text: "Parcial", icon: "◐", cls: "warn" },
  brecha: { text: "Brecha", icon: "✕", cls: "bad" },
  sin_evaluar: { text: "Sin evaluar", icon: "–", cls: "none" },
};

export default function StatusChip({ status }) {
  const s = LABELS[status] ?? LABELS.sin_evaluar;
  return (
    <span className={`chip chip-${s.cls}`}>
      <span aria-hidden="true">{s.icon}</span> {s.text}
    </span>
  );
}

export const STATUS_OPTIONS = ["cumple", "parcial", "brecha"];
export const statusText = (status) => (LABELS[status] ?? LABELS.sin_evaluar).text;
