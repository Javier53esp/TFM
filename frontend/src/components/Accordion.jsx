import { useId, useState } from "react";

// Acordeón con el marcado y las clases oficiales de USWDS (usa-accordion).
// El JS oficial manipula el DOM y choca con React, así que el comportamiento
// (aria-expanded / hidden) se hace aquí. Con teclado: Tab, Intro y Espacio.
export default function Accordion({ title, children, headingLevel = 4, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen);
  const id = useId();
  const Heading = `h${headingLevel}`;
  return (
    <div className="usa-accordion usa-accordion--bordered">
      <Heading className="usa-accordion__heading">
        <button type="button" className="usa-accordion__button" aria-expanded={open} aria-controls={id} onClick={() => setOpen((o) => !o)}>
          {title}
        </button>
      </Heading>
      <div id={id} className="usa-accordion__content usa-prose" hidden={!open}>
        {children}
      </div>
    </div>
  );
}
