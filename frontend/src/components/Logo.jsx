// Logo inventado para la empresa FICTICIA "Nordhaven Soluciones". No es una marca real.
export default function Logo({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="Logotipo de Nordhaven Soluciones" focusable="false">
      <rect width="40" height="40" rx="9" fill="var(--logo-bg)" />
      <path d="M10 30V10l20 20V10" fill="none" stroke="var(--logo-fg)" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx="30" cy="10" r="2.6" fill="var(--logo-accent)" />
    </svg>
  );
}
