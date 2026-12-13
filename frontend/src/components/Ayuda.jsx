/**
 * «i» de ayuda: el texto aparece solo al pasar el ratón por la «i» (ver .ayuda en styles.css).
 * No tiene texto propio, para no cambiar la etiqueta del campo; el texto accesible va en aria-description del <label>.
 */
export default function Ayuda({ texto }) {
  return <span className="ayuda" data-ayuda={texto} aria-hidden="true" />;
}
