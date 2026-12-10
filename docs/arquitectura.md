# Arquitectura

## Componentes

```mermaid
flowchart LR
    U[Navegador] -->|HTTP| W[nginx + React]
    W -->|/api| B[FastAPI]
    B --> DB[(PostgreSQL + pgvector)]
    B --> E[Embeddings locales fastembed]
    B -->|solo texto de pliego y fragmentos recuperados| L[API de Anthropic]
```

- **Web (React, Vite):** pantallas de oportunidades, documento (requisitos y contraste), conocimiento y usuarios. En Docker la sirve nginx, que reenvía `/api` al backend.
- **Backend (FastAPI):** API REST con autenticación JWT. Lee los documentos (PDF, Word, Excel, PowerPoint, texto), los guarda y orquesta la IA.
- **PostgreSQL + pgvector:** datos relacionales y búsqueda vectorial (similitud coseno) en la misma base de datos.
- **Embeddings locales:** `fastembed` con el modelo `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensiones). Los documentos de la empresa **no salen** de la máquina para indexarlos.
- **LLM (API de Anthropic):** extrae requisitos del pliego y valora cada uno frente a las evidencias. Salida estructurada validada con Pydantic.

## Flujo de datos

1. **Conocimiento:** documento → texto → fragmentos de ~450 caracteres → embedding local → tabla de fragmentos con su vector.
2. **Extracción:** texto del pliego → LLM → lista de requisitos (código, texto, categoría, obligatorio, cita literal). El backend comprueba que cada cita existe literalmente en el texto del pliego (`quote_verified`).
3. **Contraste:** para cada requisito se calcula su embedding, se recuperan los 8 fragmentos más parecidos y el LLM recibe **solo esos fragmentos**, en tandas de 10 requisitos. Devuelve cumple, parcial o brecha, una justificación y los ids de las evidencias en que se basa.
4. **Validación:** las citas a fragmentos que no se le dieron se descartan, y un cumple o parcial sin evidencia válida se fuerza a brecha. Los requisitos que la IA no devuelve quedan «sin evaluar».
5. **Revisión humana:** una persona acepta o rechaza requisitos y puede corregir cualquier veredicto, que queda marcado.
6. **Mejoras de la oferta:** para los requisitos en brecha o parcial, el LLM recibe el requisito, el veredicto, la justificación y las evidencias ya citadas, y propone acción, riesgo y un borrador de texto. Una segunda llamada hace la revisión global (resumen, incoherencias, diferenciales). Las propuestas se descartan si el contraste se repite y son editables por una persona.

7. **Histórico y viabilidad económica (sin IA):** el estado de la oferta (`offer_results`) y los datos económicos (`economic_analyses`) los escribe una persona; el histórico agrupa por el nombre del cliente y la viabilidad se calcula en `backend/app/economics.py` (función `compute`). Son dos tablas nuevas, así que `create_all` las crea al arrancar sin tocar las existentes.

## Decisiones de diseño

| Decisión | Motivo |
|---|---|
| La IA propone, la persona decide | Es una herramienta de apoyo a una decisión comercial; los errores de la IA no deben pasar sin revisión. |
| Cita literal verificada por código | Detecta paráfrasis o invenciones en la extracción sin depender de la propia IA. |
| El LLM solo ve las evidencias recuperadas | Evita que «complete» con conocimiento externo; si no hay evidencia, es una brecha. |
| Embeddings locales | Privacidad y coste: no se envían los documentos corporativos para indexarlos. |
| Los datos del contrato (presupuesto, plazo, puntuaciones) son «informativos» | No son capacidades de la empresa; contarlos como brechas distorsionaba el resumen. |
| Los importes, márgenes y veredictos económicos los calcula el código | Son cifras que no pueden inventarse ni variar entre ejecuciones; la persona escribe los datos y ve los escenarios. |
| El histórico se agrupa por el nombre del cliente | Evita una tabla de clientes en este MVP; el inconveniente es que «Acme» y «Acme S.A.» son clientes distintos. |
| Mismo stack desde el inicio (FastAPI, PostgreSQL, React, JWT, Docker) | Evitar migraciones costosas; las piezas se añadieron una a una por fases. |
| El rol y el estado activo se leen de la base de datos en cada petición | Desactivar a alguien o cambiarle el rol surte efecto al instante, a pesar de que el JWT dure 8 horas. |
| Repositorio público: sin credenciales ni datos reales | Todos los datos de demostración son ficticios o públicos; los secretos solo viven en `.env`. |

## Diseño visual

La interfaz sigue el [U.S. Web Design System (USWDS)](https://designsystem.digital.gov/) 3.x: se importa su CSS oficial (`@uswds/uswds`) y se usan sus clases (`usa-button`, `usa-input`, `usa-alert`, `usa-accordion`). Decisiones:

- **Variables centralizadas** en `frontend/src/styles.css` (bloque `:root`): colores, tipografía (Source Sans Pro, la de USWDS), espaciado y estados. Las pantallas nuevas deben usar solo esas variables.
- **Modo claro y oscuro** con un botón en la cabecera (`data-theme` en `<html>`, se recuerda en `localStorage`; la primera vez siempre se abre en modo claro). USWDS no trae modo oscuro oficial: el oscuro es propio, sobrescribe las variables y todos los pares de color comprobados superan el contraste AA (4,5:1).
- **Acordeón** (`components/Accordion.jsx`) con el marcado y las clases oficiales; el JS oficial manipula el DOM y choca con React, así que el comportamiento se hace en React (`aria-expanded`, `hidden`; teclado: Tab, Intro, Espacio).
- **Identidad**: empresa ficticia «FICTICIA» con logo inventado en SVG (`components/Logo.jsx`). No se usa el banner ni el sello del Gobierno de EE. UU.
- **Responsive**: móvil (< 40 em), tablet y escritorio; botones a ancho completo en móvil.

## Seguridad

- Contraseñas con argon2; mensajes de error idénticos para usuario inexistente y contraseña errónea; bloqueo temporal tras 5 fallos.
- Todos los endpoints exigen sesión salvo `/health` y `/auth/login`; la gestión de usuarios y el borrado de conocimiento son solo de administradores.
- El contenido de pliegos y documentos se trata como **datos**, no como instrucciones, en los prompts (mitigación básica de inyección de instrucciones).
- Subidas: tamaño máximo (20 MB), nombre de archivo generado por el servidor (no se usa el del usuario para rutas).
- La base de datos solo se publica en `127.0.0.1`; en Docker únicamente se expone la web.

## Límites conocidos

- **Sin OCR:** los PDF escaneados (imagen) no se pueden leer.
- **Resultados no deterministas:** dos ejecuciones pueden diferir en requisitos límite.
- **Recuperación limitada:** el modelo de embeddings lee unos 128 tokens, por lo que los fragmentos son cortos y puede perderse contexto entre fragmentos; mejorar la recuperación (más fragmentos, reordenación, búsqueda mixta con palabras clave) es una vía de mejora.
- **Los textos de la oferta generados por IA no se verifican automáticamente:** la regla de no inventar capacidades está en el prompt y no hay una comprobación por código como la de las citas; por eso se presentan como borradores y hay que revisarlos.
- **Medición formal de calidad: herramienta lista, medición pendiente.** `python -m app.ai.evaluate` compara la IA con una referencia hecha por una persona (ver abajo), pero todavía no hay referencias revisadas ni cifras; hasta entonces la calidad se ha valorado a ojo.
- **Tablas:** se crean al arrancar (`create_all`), sin migraciones; un cambio de esquema exige recrearlas.
- **Sesión:** el token se guarda en el navegador (`localStorage`) y el bloqueo de intentos está en memoria del proceso. En producción convendría HTTPS (proxy inverso), cookies `HttpOnly` y un almacén compartido para los intentos.
- **Un solo conocimiento corporativo compartido:** no hay varias empresas ni permisos por oportunidad.

## Resultados preliminares (sin medición formal)

- **Pliego ficticio de gestión documental** (2 páginas, con conocimiento ficticio): 21 requisitos extraídos, todos con cita; tras clasificar 5 como informativos, el contraste dio 10 cumple, 2 parcial y 4 brecha sobre 16 evaluables. Las brechas coincidían con lo que el corpus no contiene a propósito (cifrado, plan en 15 días, OCR propio, sede electrónica). Un fallo detectado en la primera prueba (ISO 27001 marcada como brecha por no recuperarse el fragmento correcto) dejó de ocurrir tras subir de 5 a 8 los fragmentos por requisito y reforzar la instrucción de leer todas las evidencias (con una sola repetición, no se puede afirmar cuál de los dos cambios lo resolvió).
- **Pliego real largo de RR.HH.** (con el mismo conocimiento, de otro sector): 87 requisitos extraídos en menos de dos minutos. Casi todos salieron como brecha o parcial, lo esperado al ser de otro ámbito, sin inventar evidencias. No se ha medido cuántos requisitos se dejó sin extraer.

## Medición de la calidad (`backend/app/ai/evaluate.py`)

- **Referencia humana** en JSON (`data/evaluacion/`): requisitos del pliego con su cita literal y, opcionalmente, categoría, obligatorio, veredicto de contraste y en qué documento del corpus está la prueba.
- **Extracción:** cada requisito de la referencia se empareja uno a uno con el extraído más parecido (similitud de palabras entre citas, umbral 0,4). Cobertura = encontrados / referencia; precisión = encontrados / extraídos. Los «sobrantes» pueden ser requisitos reales que la persona no marcó, por eso se listan para revisarlos.
- **Contraste:** se ejecuta sobre los requisitos de la **referencia**, no sobre los extraídos, para que un fallo de la extracción no contamine esta medida. Usa el mismo troceado, embeddings y 8 fragmentos por requisito que la aplicación, en memoria. Se informa de concordancia, kappa de Cohen, matriz de confusión, falsos «cumple» (el error más peligroso), falsas brechas y, si la referencia lo indica, si la recuperación trajo el documento correcto (separa fallos de búsqueda de fallos de razonamiento).
- **Repeticiones y modelos:** `--repeticiones N` da media y rango (la IA no es determinista) y `--modelo` permite comparar modelos.
- **Límites:** con pocos requisitos el kappa es inestable; el emparejamiento por palabras puede fallar si la IA reparte una cláusula en varios requisitos; y una referencia que parte del borrador de la IA puede estar sesgada hacia ella.

## Hoja de ruta

1. Medición de calidad con una referencia humana (extracción y contraste), comparando modelos.
2. Endurecimiento para producción (HTTPS, migraciones, cookies seguras, OCR opcional).
