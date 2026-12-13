import { Link } from "react-router-dom";
import Accordion from "../components/Accordion.jsx";
import { useAuth } from "../auth.jsx";

// Qué hace la plataforma, con el alcance completo del proyecto (README, apartado 5).
const ALCANCE = [
  { nombre: "Oportunidades y pliegos", texto: "Reúne en un solo sitio cada oportunidad comercial y los documentos del cliente.", hecho: true },
  { nombre: "Extracción de requisitos", texto: "La IA lee el pliego y lista sus requisitos, cada uno con su cita literal.", hecho: true },
  { nombre: "Conocimiento corporativo", texto: "Guarda lo que la empresa sabe hacer: metodologías, referencias, perfiles, certificaciones.", hecho: true },
  { nombre: "Viabilidad técnica", texto: "Contrasta cada requisito con ese conocimiento: cumple, parcial o brecha, con evidencias.", hecho: true },
  { nombre: "Mejora de la oferta", texto: "Propone acciones y borradores de texto para los requisitos con brecha o cumplimiento parcial.", hecho: true },
  { nombre: "Histórico de ofertas por cliente", texto: "Consulta las ofertas anteriores a un mismo cliente, sus resultados y los textos que puedes reutilizar.", hecho: true },
  { nombre: "Viabilidad económica", texto: "Estima costes, márgenes y rentabilidad, y compara escenarios. Los cálculos los hace el programa.", hecho: true },
];

const PROBLEMAS = [
  ["«No se puede conectar con el backend»", "El backend o Docker no están arrancados."],
  ["«Sesión no válida o caducada»", "Pasaron 8 horas o el servidor se reinició. Vuelve a iniciar sesión."],
  ["«La clave de la API no es válida»", "Pide a quien administra la web que revise la clave de la IA."],
  ["Un documento sale con 0 fragmentos", "Es un PDF escaneado (imagen): la aplicación no hace OCR."],
  ["«Formato no admitido»", "Exporta Pages, Numbers, Keynote o Office antiguo a PDF, .docx, .xlsx o .pptx."],
  ["«Ya hay requisitos / ya hay un contraste»", "Repetir pide confirmación porque sustituye lo anterior."],
];

export default function Instrucciones() {
  const user = useAuth()?.user;
  return (
    <>
      <h1>Instrucciones</h1>

      <h2>La idea general</h2>
      <p>
        Esta web ayuda a una empresa a <strong>preparar ofertas comerciales y responder a licitaciones</strong> con menos esfuerzo y más
        calidad. Centraliza los documentos del cliente, guarda el conocimiento de la empresa y usa inteligencia artificial para leer los
        pliegos, comprobar si la empresa puede cumplir cada requisito y proponer cómo mejorar la oferta.
      </p>
      <div className="card">
        <p>
          <strong>La IA propone y tú decides.</strong> Todo resultado de la IA es un borrador que puedes revisar y editar, y lo que
          editas queda marcado. La IA solo ve los datos que se le dan: si algo no consta, aparece como brecha o como{" "}
          <code>[COMPLETAR: …]</code>, nunca se inventa. Los importes, porcentajes y estados los calcula el programa, no la IA.
        </p>
      </div>

      <h2>Qué abarca</h2>
      <p className="muted">El proyecto completo. Lo marcado como «Próximamente» aún no está disponible; ahora mismo todo lo anterior ya funciona.</p>
      <ul className="list scope-list">
        {ALCANCE.map((a) => (
          <li key={a.nombre}>
            <div className="list-row">
              <span>
                <strong>{a.nombre}</strong>
                <br />
                <span className="muted">{a.texto}</span>
              </span>
              <span className={`chip ${a.hecho ? "chip-ok" : "chip-none"}`}>{a.hecho ? "Disponible" : "Próximamente"}</span>
            </div>
          </li>
        ))}
      </ul>

      <h2>Paso a paso</h2>
      <ol className="usa-process-list">
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Inicia sesión</h3>
          <p>
            Entra con el correo y la contraseña que te hayan dado. La sesión dura 8 horas. Tras cinco intentos fallidos seguidos, el
            acceso se bloquea un minuto.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Carga el conocimiento de la empresa</h3>
          <p>
            En <Link to="/conocimiento">Conocimiento corporativo</Link>, sube los documentos que describen lo que la empresa sabe hacer
            (PDF con texto, Word, Excel, PowerPoint, .txt o .md). Se hace una vez y se actualiza cuando cambie algo. Usa la búsqueda por
            significado para comprobar que se ha cargado bien: importa el orden de los resultados, no el porcentaje.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Crea una oportunidad y sube el pliego</h3>
          <p>
            En <Link to="/">Oportunidades</Link>, crea una con su nombre y cliente, ábrela y sube el pliego.
            Después, <strong>pulsa el nombre del pliego</strong> en la lista de documentos: ahí se abre su página, donde están la extracción
            de requisitos, el contraste y la propuesta de mejoras. En los campos de <em>Estado de la oferta</em> y <em>Viabilidad económica</em>{" "}
            verás una <strong>«i»</strong>: pasa el ratón por el campo para leer qué significa.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Extrae y revisa los requisitos</h3>
          <p>
            Pulsa <strong>Extraer requisitos con IA</strong> (tarda desde unos segundos hasta un par de minutos). Cada requisito muestra su
            categoría, si es obligatorio y la cita literal del pliego. <strong>Acepta o rechaza</strong> cada uno: los rechazados no cuentan
            en el contraste. Si ves «Cita no encontrada en el pliego», la IA ha parafraseado: compruébalo a mano.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Contrasta con el conocimiento</h3>
          <p>
            Pulsa <strong>Contrastar con el conocimiento</strong>. Cada requisito recibe un veredicto con su justificación y evidencias:
            ✓ <strong>Cumple</strong>, ◐ <strong>Parcial</strong> o ✕ <strong>Brecha</strong>. Si no estás de acuerdo, cámbialo con «Cambiar
            a»; quedará marcado como corregido por una persona.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Propón mejoras de la oferta</h3>
          <p>
            Pulsa <strong>Proponer mejoras de la oferta</strong>. Para cada brecha o cumplimiento parcial verás una acción, su riesgo y un
            borrador de texto editable, además de una revisión global. Donde falte información aparecerá{" "}
            <code>[COMPLETAR: …]</code>.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Filtra y descarga el Excel</h3>
          <p>Filtra por estado o por obligatorios y pulsa <strong>Descargar Excel</strong> para trabajar o compartir el resultado.</p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Calcula la viabilidad económica</h3>
          <p>
            En la oportunidad, apartado <strong>Viabilidad económica</strong>, añade los costes (personal, subcontratación, licencias…),
            un porcentaje de imprevistos y el precio de la oferta, y fija tu margen objetivo y tu margen mínimo. Al pulsar{" "}
            <strong>Guardar y calcular</strong> el programa calcula el margen, el precio necesario para llegar al objetivo y cómo cambia
            todo si los costes suben un 10 % o un 20 %, o si el precio baja un 5 % o un 10 %. El veredicto es{" "}
            <strong>Viable</strong> (margen igual o superior al objetivo), <strong>Ajustada</strong> (entre el mínimo y el objetivo) o{" "}
            <strong>No viable</strong>. Los importes los escribes tú: la IA no inventa cifras.
          </p>
        </li>
        <li className="usa-process-list__item">
          <h3 className="usa-process-list__heading">Anota el resultado y consulta el histórico</h3>
          <p>
            En <strong>Estado de la oferta</strong> indica si está en preparación, presentada, ganada, perdida o descartada, con el importe
            ofertado y unas notas (por qué se ganó o se perdió). En <strong>Histórico del cliente</strong> verás las demás oportunidades del
            mismo cliente (se reconocen por el nombre del cliente, sin distinguir mayúsculas), su resultado y la tasa de éxito, y podrás{" "}
            <strong>ver los textos reutilizables</strong> de sus ofertas para adaptarlos.
          </p>
        </li>
        {user?.role === "admin" && (
          <li className="usa-process-list__item">
            <h3 className="usa-process-list__heading">Administración (solo administradores)</h3>
            <p>
              En <Link to="/usuarios">Usuarios</Link> puedes crear cuentas, cambiar contraseñas y roles, o desactivar cuentas. No hay
              auto-registro.
            </p>
          </li>
        )}
      </ol>

      <h2>Cómo interpretar el resultado</h2>
      <ul>
        <li>La barra de resumen cuenta solo los requisitos evaluables y avisa de las brechas en requisitos <strong>obligatorios</strong>: son las que importan antes de decidir si se presenta una oferta.</li>
        <li>Una brecha puede significar que la empresa no lo hace <strong>o</strong> que no está documentado. Si crees que se cumple, sube el documento que lo demuestra y repite el contraste.</li>
        <li>Si repites el contraste se pierden tus correcciones y la propuesta de mejoras anterior (te avisa antes).</li>
        <li>La IA no es determinista: dos ejecuciones pueden diferir en algún caso límite. La última palabra es siempre tuya.</li>
      </ul>

      <h2>Problemas frecuentes</h2>
      {PROBLEMAS.map(([sintoma, causa]) => (
        <Accordion key={sintoma} title={sintoma} headingLevel={3}>
          <p>{causa}</p>
        </Accordion>
      ))}
    </>
  );
}
