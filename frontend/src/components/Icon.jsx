import sprite from "@uswds/uswds/img/sprite.svg";

// Iconos oficiales de USWDS (sprite). Son decorativos: el texto del botón o enlace ya dice qué hace.
export default function Icon({ name, size = 3 }) {
  return (
    <svg className={`usa-icon usa-icon--size-${size} icon`} aria-hidden="true" focusable="false" role="img">
      <use href={`${sprite}#${name}`} />
    </svg>
  );
}

// USWDS no trae iconos de luna ni de sol: se dibujan aquí.
export function MoonIcon() {
  return (
    <svg className="icon" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="currentColor">
      <path d="M21 12.8A8.5 8.5 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
    </svg>
  );
}

export function SunIcon() {
  return (
    <svg className="icon" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="12" cy="12" r="4" fill="currentColor" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" />
    </svg>
  );
}
