// Logo inventado para la empresa FICTICIA "FICTICIA". No es una marca real.
export default function Logo({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="Logotipo de FICTICIA" focusable="false">
      <rect width="40" height="40" rx="9" fill="var(--logo-bg)" />
      <path d="M13 31V9h15M13 19.5h11" fill="none" stroke="var(--logo-fg)" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx="29" cy="30" r="3" fill="var(--logo-accent)" />
    </svg>
  );
}
