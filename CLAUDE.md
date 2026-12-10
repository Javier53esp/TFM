# Instrucciones para trabajar en este repositorio

Proyecto: plataforma web que ayuda a preparar ofertas comerciales y licitaciones (TFM de un máster). Lee primero el `README.md`, `docs/arquitectura.md` y `docs/guia_de_uso.md`: describen qué hace, cómo se ejecuta y qué decisiones de diseño se tomaron.

## Cómo trabajar con la persona

- Responde **siempre en español**. La persona está haciendo su primer proyecto de programación y tiene poco tiempo libre: explica con claridad, paso a paso, y dile exactamente qué ejecutar y dónde.
- Trabaja en **Windows con PowerShell 5.1** (rutas del estilo `C:\Users\...`). Da los comandos para PowerShell. Si un script de PowerShell se bloquea: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Prefiere que pegue el **texto** de la consola; las capturas valen para lo visual.
- Que sea **honesto con lo no probado**: si no se ha podido ejecutar algo (por ejemplo la IA real o Docker en el entorno de la sesión), dilo y pide que lo pruebe la persona.
- Con una función nueva: ramas pequeñas, un PR por cambio, tests, y documentación (README y `docs/`) actualizada.

## Reglas que no se rompen

- **El repositorio es público.** Nada de credenciales, claves de API, contraseñas ni datos reales o confidenciales. Solo datos ficticios o públicos (`data/demo/`). Los secretos viven solo en `.env` (ignorado por git).
- La clave de la API de Anthropic va en `LLM_API_KEY` del `.env`; no se pega en chats ni se sube.
- La IA **propone y la persona decide**: todo resultado de IA es un borrador revisable y editable; lo editado queda marcado.
- La IA no debe inventar: solo ve datos que se le dan, las citas se verifican por código y lo que no consta es una brecha o un `[COMPLETAR: ...]`. Lo que se pueda calcular (importes, porcentajes, estados) lo calcula el código, no la IA.
- Todo endpoint (salvo `/health` y `/auth/login`) exige sesión; la gestión de usuarios y el borrado de conocimiento son de administradores.

## Stack y estructura

FastAPI + SQLAlchemy (PostgreSQL con pgvector; SQLite en los tests), React (Vite), JWT, Docker. IA: API de Anthropic (`claude-sonnet-5-5` por defecto, configurable con `LLM_MODEL`); embeddings **locales** con `fastembed`.

```
backend/app/        API: oportunidades, documentos, conocimiento, contraste, mejoras, usuarios, exportación
backend/app/ai/     extractor, assessor, improver, embeddings, llm (cliente común y errores)
backend/app/readers.py   lectura de PDF, Word, Excel, PowerPoint, txt y md
frontend/src/      páginas (pages/), componentes, api.js (todas las llamadas), auth.jsx, session.js
tests/backend/     pytest con IA y embeddings falsos (conftest.py)
frontend/src/test/ Vitest + Testing Library
```

## Comandos

- Todo en Docker: `docker compose --profile app up -d --build` (web en http://localhost:8080). Solo base de datos: `docker compose up -d`.
- Tests backend (desde la raíz, sin Docker ni clave): `python -m pytest`. Con PostgreSQL real: variable `TEST_DATABASE_URL` (esa base se vacía).
- Tests frontend: `cd frontend; npm test`. Compilar: `npm run build`.
- Crear usuario: `python -m app.create_user correo --role admin|user`. Datos de demo: `python -m app.ai.load_demo [url]`.

## Convenciones de código

- Patrón de los módulos con IA: la llamada va en `backend/app/ai/<modulo>.py` con salida estructurada (Pydantic, `parse_structured`), el endpoint en `backend/app/<modulo>.py`, y los tests usan `FakeLLM`/`use_llm` de `tests/backend/conftest.py`. Si la IA falla al repetir una operación, se conserva lo anterior (502).
- Los endpoints nuevos se registran en `main.py` con `dependencies=protected`.
- Las tablas se crean con `create_all` (sin migraciones): un cambio de esquema en una base ya existente exige añadir la columna a mano o recrearla; hay que avisar a la persona.
- Los textos de la interfaz y los mensajes de error van en español.
- PRs: contra `main`, y si el repositorio tiene plantilla de PR, respetar sus apartados.

## Estado (actualizar al cerrar cada bloque)

Hecho: autenticación y roles; oportunidades y pliegos; extracción de requisitos con citas verificadas; conocimiento corporativo con búsqueda semántica local; contraste requisito a requisito con revisión humana; filtros y exportación a Excel; propuesta de mejoras de la oferta (5.7); Docker completo; documentación.

Pendiente, por orden:
1. **Rediseño visual** de la web con un estándar de diseño que elegirá la persona (colores, tipografías, responsive). Idealmente antes de añadir pantallas nuevas, y centralizado en variables CSS.
2. **Histórico de ofertas por cliente** (README 5.4).
3. **Viabilidad económica** (README 5.5): el cálculo lo hace el código, no la IA.
4. **Medición formal de calidad de la IA** con una referencia hecha por una persona (extracción: cobertura y precisión; contraste: concordancia). Ver los límites en `docs/arquitectura.md`.
5. Capturas de pantalla para la guía, y una base de datos limpia con solo el corpus de demostración para la entrega.
