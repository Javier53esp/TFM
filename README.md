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

## 3. Instalación y ejecución

Estado: **fase 0** (solo la base de datos). El plan completo está en [docs/propuesta_MVP.md](docs/propuesta_MVP.md).

Requisitos: Git y Docker Desktop.

```bash
git clone https://github.com/Javier53esp/TFM.git
cd TFM
cp .env.example .env        # en Windows (PowerShell): copy .env.example .env
# edita .env y cambia las contraseñas
docker compose up -d        # arranca PostgreSQL con pgvector
docker compose ps           # el servicio "db" debe aparecer como healthy
```

Para comprobar que pgvector está activo:

```bash
docker compose exec db psql -U tfm -d tfm -c "SELECT extname FROM pg_extension;"
```

Debe aparecer `vector` en la lista.

### Backend (fase 1)

Requisitos: Python 3.11 o superior y la base de datos arrancada (paso anterior).

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # en Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Abre <http://localhost:8000/docs>: desde esa página puedes crear una oportunidad, subir un pliego en PDF y ver el texto extraído. Para ejecutar los tests (no necesitan Docker), desde la raíz del repositorio: `python -m pytest`.

### Extracción de requisitos con IA (fase 2)

1. Crea una clave en la [consola de Anthropic](https://console.anthropic.com) (Settings, API keys) y pégala en tu `.env` como `LLM_API_KEY=...`. Nunca la subas a GitHub ni la compartas.
2. El modelo por defecto es `claude-sonnet-5-5` (más barato). Para más calidad, pon `LLM_MODEL=claude-opus-5-5`.
3. Prueba rápida sin base de datos, desde la carpeta `backend` con el entorno activado:

```powershell
python -m app.ai.cli ..\data\demo\pliegos\04_pliego_breve_software_gestion.pdf
```

4. O desde `http://localhost:8000/docs`: sube un pliego a una oportunidad y ejecuta `POST /documents/{id}/extract-requirements`. Cada requisito trae su cita literal del pliego y `quote_verified`, que indica si esa cita existe de verdad en el documento. La revisión humana se hace con `PATCH /requirements/{id}` (aceptar, rechazar o corregir).

### Conocimiento corporativo (fase 3)

Búsqueda por significado en los documentos de la empresa, con embeddings **locales** (sin API ni clave). La primera vez que se usa descarga un modelo de unos 220 MB, así que la primera subida o búsqueda tarda más.

1. Con el backend arrancado, carga el corpus ficticio de ejemplo (desde la carpeta `backend`): `python -m app.ai.load_demo`
2. En `http://localhost:8000/docs`: `GET /knowledge/search`, por ejemplo con `q = certificación ISO 27001` o `q = experiencia en gestión documental`. Devuelve los fragmentos más parecidos con su documento de origen y una puntuación.
3. Para añadir tus propios documentos (PDF, Word, Excel, PowerPoint, .txt o .md; los formatos de Mac como Pages se exportan antes a PDF o Office): `POST /knowledge/documents`. Para borrarlos: `DELETE /knowledge/documents/{id}`.

### Contraste con el conocimiento corporativo (fase 4)

Para cada requisito de un pliego, el sistema busca en el conocimiento de la empresa los fragmentos más parecidos y la IA decide si **se cumple**, **se cumple en parte** o hay una **brecha**, explicando por qué y citando los fragmentos usados. La IA solo ve esos fragmentos; si cita uno que no se le dio, se descarta y el requisito pasa a brecha. Necesita la clave de la fase 2.

Orden de uso en `http://localhost:8000/docs`:
1. Sube un pliego a una oportunidad y extrae sus requisitos (fase 2).
2. Carga el conocimiento de la empresa (fase 3, por ejemplo con `python -m app.ai.load_demo`).
3. `POST /documents/{id}/assess-requirements`: devuelve un resumen (cumple, parcial, brecha, sin evaluar y brechas en requisitos obligatorios).
4. `GET /documents/{id}/assessments`: cada requisito con su valoración y evidencias. Los requisitos que hayas rechazado no cuentan.
5. `PATCH /assessments/{id}`: corregir el estado o la justificación (queda marcado como corregido por una persona).

### Interfaz web (fase 5)

Requisitos: [Node.js](https://nodejs.org) 20 o superior (LTS). Con el backend arrancado, en otra consola:

```powershell
cd frontend
npm install
npm run dev
```

Abre <http://localhost:5173>. Más detalles en `frontend/README.md`.

### Toda la aplicación en Docker (fase 6b)

Con un solo comando arrancan la base de datos, el backend y la web, sin instalar Python ni Node en la máquina. Hace falta Docker Desktop abierto y el archivo `.env` rellenado (base de datos, `LLM_API_KEY`, `JWT_SECRET`, `ADMIN_EMAIL` y `ADMIN_PASSWORD`, ver `.env.example`):

```powershell
docker compose --profile app up -d --build
```

La primera vez tarda varios minutos (descarga e instala todo). Después abre <http://localhost:8080> (puerto cambiable con `WEB_PORT` en `.env`). Para ver los registros: `docker compose logs -f backend`. Para pararlo: `docker compose --profile app down` (los datos se conservan en volúmenes de Docker).

- Sin `--profile app`, `docker compose up -d` sigue arrancando solo la base de datos, para trabajar en desarrollo con `uvicorn` y `npm run dev`.
- En este modo solo se expone la web; el backend es accesible únicamente a través de ella (`/api`).
- El modelo de embeddings (~220 MB) se descarga la primera vez que se sube un documento de conocimiento y queda guardado en un volumen.
- El backend de Docker no publica el puerto 8000, así que no choca con `uvicorn` si lo tienes abierto; pero ambos usarían la misma base de datos, así que conviene tener solo uno en marcha.
- Tras cambiar el código: `docker compose --profile app up -d --build`.

### Usuarios y roles (fase 6)

Toda la API y la web exigen iniciar sesión (solo `/health` y `/auth/login` son públicos). Hay dos roles:
**administrador** (gestiona usuarios y puede borrar conocimiento corporativo) y **usuario** (trabaja con oportunidades, requisitos y contraste).

1. En tu `.env` define `ADMIN_EMAIL` y `ADMIN_PASSWORD` (mínimo 10 caracteres) y, mejor, un `JWT_SECRET` largo y aleatorio (ver `.env.example`).
2. Reinicia el backend: si no hay ningún usuario, crea ese primer administrador. Después puedes borrar `ADMIN_PASSWORD` del `.env`.
3. Entra en la web con ese correo y contraseña. Los administradores ven la pestaña **Usuarios** para crear usuarios, cambiar contraseñas y roles, o desactivar cuentas (la sesión de una cuenta desactivada se corta al instante).
4. Por terminal también se puede crear un usuario: `cd backend`, `python -m app.create_user correo@ejemplo.com --role user`.

Detalles: contraseñas guardadas con argon2, sesión con JWT de 8 horas, bloqueo de un minuto tras 5 intentos fallidos con el mismo correo, y siempre tiene que quedar al menos un administrador activo.

## 4. Estructura del proyecto

Arquitectura modular que separa las responsabilidades de la aplicación:

- **frontend/**: interfaz de usuario (React, fase 5).
- **backend/**: lógica de negocio y API (FastAPI, fase 1).
- **database/**: modelos, migraciones y scripts de inicialización (`init/`).
- **ai/**: extracción de requisitos, RAG y prompts (fase 2).
- **tests/**: pruebas unitarias y de integración.
- **docs/**: documentación funcional y técnica (incluye la propuesta de MVP).
- **data/demo/**: datos de demostración (públicos o ficticios).
- **docker-compose.yml**: servicios en contenedores.
- **.env.example**: plantilla de variables de entorno.

La estructura definitiva se actualizará conforme avance el desarrollo.

## 5. Funcionalidades principales

### 5.1. Autenticación y gestión de usuarios

- Registro y autenticación de usuarios.
- Gestión de sesiones.
- Control de acceso a las funcionalidades.
- Gestión de roles y permisos.

### 5.2. Gestión de documentación de licitaciones

- Creación y gestión de oportunidades comerciales.
- Carga de documentos de licitación.
- Extracción y análisis de contenido mediante IA.
- Identificación de requisitos técnicos, económicos y administrativos.
- Identificación de entregables y criterios de evaluación.

### 5.3. Gestión del conocimiento corporativo

- Carga y clasificación de documentación corporativa.
- Gestión de metodologías, servicios y capacidades.
- Incorporación de referencias y experiencias previas.
- Búsqueda semántica de información.
- Recuperación de conocimiento relevante para cada oferta.

### 5.4. Histórico de ofertas por cliente

- Registro y consulta de ofertas anteriores.
- Clasificación de ofertas por cliente, servicio y estado.
- Reutilización de contenidos y experiencias previas.
- Consulta de resultados históricos de oportunidades comerciales.

### 5.5. Análisis de viabilidad económica

- Estimación de costes en función de los perfiles profesionales necesarios.
- Cálculo de costes directos e indirectos.
- Estimación de ingresos, márgenes y rentabilidad.
- Comparación de escenarios económicos.
- Identificación de riesgos económicos.

### 5.6. Análisis de viabilidad técnica

- Identificación de las capacidades requeridas por el cliente.
- Evaluación de las capacidades disponibles en la empresa.
- Análisis del grado de cumplimiento de los requisitos.
- Identificación de brechas de capacidades.
- Detección de riesgos y dependencias técnicas.

### 5.7. Análisis y propuesta de mejoras de la oferta

- Evaluación de la oferta frente a los requisitos del cliente.
- Identificación de requisitos no cubiertos.
- Detección de inconsistencias y carencias.
- Generación de recomendaciones de mejora mediante IA.
- Propuesta de elementos diferenciales y de valor añadido.

Las recomendaciones generadas por la inteligencia artificial estarán sujetas a revisión y validación humana.

## 6. Usuario y contraseña de prueba

La aplicación dispondrá de un usuario de demostración que permitirá evaluar sus principales funcionalidades sin necesidad de crear una cuenta.
El resto de usuarios estarán en la BD con diferentes permisos según el rol.

> Las credenciales no se publican en este repositorio (es público). El usuario de demostración se crea con el comando de la sección «Usuarios y roles» y sus datos se entregan por separado.
