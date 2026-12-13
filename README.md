# TFM – Plataforma inteligente para la elaboración de ofertas comerciales

## Contexto del alumno

No tengo estudios previos de programación y este es mi primer proyecto de programación.
Después de haber cursado el Master, tengo muchas ideas, muuuuchas dudas y aspiro a divertirme construyendo este proyecto y no hacerlo por cumplir.
Por eso, para cumplir con el requisito de FUNDAE, entrego la propuesta para irlo desarrollando, según vaya teniendo disponibilidad (trabajo a jornada completa).
Si hay algo que no sea correcto en este planteamiento, lo cambio antes de empezar a construir nada.
Gracias!!

## 1. Descripción general del proyecto

El proyecto consiste en el diseño y desarrollo de una aplicación web que facilite la preparación, el análisis y la evaluación de ofertas comerciales en respuesta a solicitudes de clientes y procesos de licitación, mediante la integración de diferentes módulos funcionales y capacidades de inteligencia artificial.

La aplicación permitirá centralizar la documentación de las licitaciones, gestionar el conocimiento corporativo, consultar el histórico de ofertas y evaluar la viabilidad económica y técnica de nuevas oportunidades comerciales.

Mediante el uso de inteligencia artificial, el sistema será capaz de analizar la documentación disponible, identificar requisitos, detectar posibles riesgos, evaluar el grado de adecuación de las capacidades de la empresa a las necesidades del cliente y proponer mejoras sobre las ofertas elaboradas.

El objetivo principal es reducir el esfuerzo necesario para preparar ofertas comerciales, mejorar su calidad, facilitar la toma de decisiones y potenciar la reutilización del conocimiento corporativo.

## 2. Stack tecnológico utilizado

El siguiente stack tecnológico es la propuesta inicial, lo iré validando durante el desarrollo del proyecto.

| Componente | Tecnología propuesta |
|---|---|
| Frontend | React |
| Backend | Python y FastAPI |
| Base de datos relacional | PostgreSQL |
| Base de datos vectorial | pgvector |
| Inteligencia artificial | Modelos LLM mediante API |
| Recuperación de conocimiento | Arquitectura RAG |
| Autenticación | JWT |
| Control de versiones | Git y GitHub |
| Entorno de desarrollo | Visual Studio Code |
| Programación asistida por IA | Claude Code |
| Contenedores | Docker |
| Documentación | Markdown |

**Concreción en la implementación:** la IA usa la API de Anthropic (por defecto `claude-sonnet-5-5`, configurable); los embeddings se calculan en local con `fastembed` (modelo multilingüe de 384 dimensiones), sin enviar los documentos a ningún servicio; el frontend usa Vite, React y React Router; las contraseñas se guardan con argon2 y la sesión es un JWT.

## 3. Instalación y ejecución

Hay dos formas de ejecutar la aplicación. Si solo quieres usarla o enseñarla, usa la **opción A** (Docker). Para desarrollar, la **opción B**.

Requisitos: Git y Docker Desktop (opción A); además Python 3.11 o superior y Node.js 20 o superior (opción B).

### 3.1. Configuración inicial (común)

```powershell
git clone https://github.com/Javier53esp/TFM.git
cd TFM
copy .env.example .env        # en Linux/macOS: cp .env.example .env
```

Edita `.env` (nunca lo subas a GitHub: está en `.gitignore`). Lo importante:

| Variable | Qué poner |
|---|---|
| `POSTGRES_PASSWORD` | Una contraseña para la base de datos. |
| `LLM_API_KEY` | Clave de la API de Anthropic ([consola](https://console.anthropic.com), Settings, API keys). Sin ella no funcionan la extracción de requisitos ni el contraste. |
| `LLM_MODEL` | Opcional. Por defecto `claude-sonnet-5-5` (más barato); para más calidad, `claude-opus-5-5`. |
| `JWT_SECRET` | Un secreto largo y aleatorio (en `.env.example` está el comando para generarlo). Si se deja vacío, las sesiones se cierran cada vez que se reinicia el backend. |
| `ADMIN_EMAIL` y `ADMIN_PASSWORD` | Primer administrador (contraseña de al menos 10 caracteres). Se crea al arrancar solo si aún no hay usuarios; después se puede borrar `ADMIN_PASSWORD` del `.env`. |

### 3.2. Opción A: todo en Docker

```powershell
docker compose --profile app up -d --build
```

La primera vez tarda varios minutos. Después abre <http://localhost:8080> (puerto cambiable con `WEB_PORT`) e inicia sesión con el administrador del `.env`.

- Registros: `docker compose logs -f backend`. Parar: `docker compose --profile app down` (los datos se conservan en volúmenes).
- Tras cambiar el código: repetir el comando con `--build`.
- Solo se publica la web; el backend se alcanza a través de ella (`/api`).
- El modelo de embeddings (~220 MB) se descarga la primera vez que se sube un documento de conocimiento.
- Si el puerto 5432 está ocupado en tu equipo, pon `POSTGRES_PORT=5433` en `.env`.

### 3.3. Opción B: desarrollo

Tres procesos, cada uno en su consola, con Docker Desktop abierto:

```powershell
# 1) Base de datos (PostgreSQL con pgvector)
docker compose up -d

# 2) Backend  (http://localhost:8000/docs)
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# 3) Frontend  (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Si PowerShell bloquea los scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3.4. Usuarios y datos de demostración

Hay dos roles: **administrador** (gestiona usuarios y puede borrar conocimiento) y **usuario** (trabaja con oportunidades, requisitos y contraste). Los administradores ven la pestaña **Usuarios** para crear cuentas, cambiar contraseñas y roles, o desactivarlas (la sesión de una cuenta desactivada se corta al instante).

Para crear el **usuario de demostración** (rol usuario) con la aplicación en marcha:

```powershell
# Opción A (Docker)
docker compose exec backend python -m app.create_user demo@example.com --name "Usuario demo" --role user
# Opción B (desde la carpeta backend, con el entorno activado)
python -m app.create_user demo@example.com --name "Usuario demo" --role user
```

Pide la contraseña por teclado. Para cargar los datos ficticios (corpus de la empresa y una oportunidad con el pliego de ejemplo), desde `backend` con el entorno activado:

```powershell
python -m app.ai.load_demo                              # opción B
python -m app.ai.load_demo http://localhost:8080/api    # opción A
```

Pide correo y contraseña de un usuario existente. Más detalles de los datos en [data/demo/README.md](data/demo/README.md).

### 3.5. Tests

Desde la raíz, sin Docker ni clave de API (usan una IA y unos embeddings simulados): `python -m pytest` (backend) y `cd frontend; npm test` (frontend). Para ejecutar los de backend contra una PostgreSQL real, definir `TEST_DATABASE_URL` (esa base se vacía en cada test: no uses la de desarrollo).

Medición de la calidad de la IA frente a una referencia humana (necesita la clave de la API): `python -m app.ai.evaluate --help` desde `backend`; ver [data/evaluacion/README.md](data/evaluacion/README.md).

### 3.6. Guía de uso, despliegue y arquitectura

- [docs/despliegue.md](docs/despliegue.md): cómo publicar la aplicación en un servidor con HTTPS y actualizarla.
- [docs/guia_de_uso.md](docs/guia_de_uso.md): cómo se trabaja con la aplicación paso a paso.
- [docs/arquitectura.md](docs/arquitectura.md): componentes, flujo de datos, decisiones de diseño, límites conocidos y hoja de ruta.
- [docs/propuesta_MVP.md](docs/propuesta_MVP.md): plan original del producto mínimo.

## 4. Estructura del proyecto

```
backend/app/        API (FastAPI): oportunidades, documentos, conocimiento, contraste, usuarios
backend/app/ai/     IA: extracción de requisitos, contraste, embeddings locales
frontend/src/       interfaz (React)
database/init/      script de inicialización de PostgreSQL (extensión pgvector)
tests/              pruebas de backend (pytest); las del frontend están en frontend/src/test
data/demo/          datos de demostración (ficticios o públicos)
docs/               documentación
docker-compose.yml  base de datos y, con el perfil "app", backend y web
.env.example        plantilla de variables de entorno
```

## 5. Funcionalidades principales

Estado: ✅ implementado en el MVP · ⏳ previsto, fuera del MVP.

### 5.1. Autenticación y gestión de usuarios ✅

- Inicio de sesión con JWT (8 horas) y cierre de sesión.
- Control de acceso: toda la API exige sesión salvo `/health` y `/auth/login`.
- Roles administrador y usuario. No hay auto-registro: las cuentas las crea un administrador.
- Contraseñas con argon2, bloqueo de un minuto tras 5 intentos fallidos y al menos un administrador activo siempre.

### 5.2. Gestión de documentación de licitaciones ✅

- Creación y gestión de oportunidades comerciales.
- Carga de pliegos en PDF, Word, Excel, PowerPoint, .txt o .md.
- Extracción de requisitos con IA, cada uno con su cita literal del pliego (y una comprobación de que la cita existe en el documento).
- Clasificación en técnicos, económicos, administrativos, equipo, entregables, plazos y criterios de valoración, y marcado de obligatorios y opcionales.
- Los datos del contrato que no se pueden "cumplir" (presupuesto, plazo, puntuaciones) se marcan como informativos.
- Revisión humana: aceptar, rechazar o corregir cada requisito.

### 5.3. Gestión del conocimiento corporativo ✅

- Carga y clasificación de documentación corporativa (metodologías, servicios, referencias, perfiles, certificaciones).
- Búsqueda por significado con embeddings locales y pgvector.
- Recuperación de los fragmentos relevantes para cada requisito.

### 5.4. Histórico de ofertas por cliente ✅

- Cada oportunidad tiene un estado (en preparación, presentada, ganada, perdida, descartada), el importe ofertado y notas, que anota una persona.
- La página de una oportunidad muestra las demás del mismo cliente (el nombre se compara sin distinguir mayúsculas) con su resultado, y la tasa de éxito (ganadas / (ganadas + perdidas)), calculada por el código.
- Los borradores de texto de ofertas anteriores se pueden consultar para reutilizarlos.
- ⏳ Búsqueda semántica de contenidos reutilizables entre todas las ofertas, y vista global de clientes.

### 5.5. Análisis de viabilidad económica ✅

- La persona introduce las líneas de coste, los imprevistos, el precio y sus márgenes objetivo y mínimo; **el código calcula** costes totales, margen, precio necesario para el margen objetivo y un veredicto (viable, ajustada, no viable). La IA no interviene.
- Cinco escenarios automáticos: base, costes +10 %, costes +20 %, precio −5 % y precio −10 %.
- Se avisa de las brechas obligatorias del contraste técnico como riesgo no incluido en los costes.
- ⏳ Estimación de costes a partir de histórico y detección automática de riesgos económicos.

### 5.6. Análisis de viabilidad técnica ✅ (contraste de requisitos)

- Para cada requisito, la IA decide si se cumple, se cumple en parte o hay una brecha, explicando por qué y citando los fragmentos de conocimiento usados.
- La IA solo ve los fragmentos recuperados: si cita uno que no se le dio, se descarta; sin evidencia válida, el requisito pasa a brecha.
- Resumen con el número de brechas en requisitos obligatorios, filtros por estado y exportación a Excel.
- Corrección humana del veredicto, que queda marcada.
- ⏳ Detección de riesgos y dependencias técnicas.

### 5.7. Análisis y propuesta de mejoras de la oferta ✅

- Para cada requisito con brecha o cumplimiento parcial, la IA propone una acción concreta, el riesgo (alto, medio o bajo) y un borrador de texto para la oferta.
- Revisión global: resumen de viabilidad, posibles incoherencias entre veredictos y posibles elementos diferenciales apoyados en fortalezas reales.
- La IA no puede inventar capacidades: lo que no consta aparece como `[COMPLETAR: ...]`, y lo que hay que conseguir se presenta como acción, no como un hecho.
- Todo es un borrador editable por una persona y se incluye en el Excel exportado.

Las recomendaciones generadas por la inteligencia artificial estarán sujetas a revisión y validación humana.

## 6. Usuario y contraseña de prueba

Este repositorio es público, por lo que **no contiene credenciales**. El usuario de demostración (rol usuario, sin permisos de administración) se crea con los comandos de la sección 3.4 y sus datos de acceso se entregan por separado junto con la memoria del TFM.
