# backend

API con FastAPI (fases 1 a 4).

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Comprobación de estado |
| POST | `/opportunities` | Crear oportunidad (`name`, `client` opcional) |
| GET | `/opportunities` | Listar oportunidades |
| GET | `/opportunities/{id}` | Ver una oportunidad |
| POST | `/opportunities/{id}/documents` | Subir un PDF y extraer su texto |
| GET | `/opportunities/{id}/documents` | Listar documentos de la oportunidad |
| GET | `/documents/{id}` | Ver un documento con su texto extraído |
| POST | `/documents/{id}/extract-requirements` | Extraer requisitos con IA (`?replace=true` para repetir) |
| GET | `/documents/{id}/requirements` | Listar los requisitos extraídos |
| PATCH | `/requirements/{id}` | Revisión humana: aceptar, rechazar o corregir |
| POST | `/knowledge/documents` | Subir un documento corporativo (PDF, txt o md): se trocea y se calculan sus vectores |
| GET | `/knowledge/documents` | Listar los documentos corporativos |
| DELETE | `/knowledge/documents/{id}` | Borrar un documento y sus fragmentos |
| GET | `/knowledge/search?q=...` | Búsqueda semántica con fuente y puntuación |
| POST | `/documents/{id}/assess-requirements` | Contrastar los requisitos con el conocimiento (`?replace=true` para repetir) |
| GET | `/documents/{id}/assessments` | Requisitos con su valoración (cumple, parcial, brecha) y evidencias |
| GET | `/documents/{id}/assessment-summary` | Resumen con recuento y brechas obligatorias |
| PATCH | `/assessments/{id}` | Revisión humana de la valoración |

Notas:
- La configuración se lee del `.env` de la raíz (variables `POSTGRES_*`). Si el backend corre fuera de Docker, el host es `localhost`.
- Los PDF se guardan en `data/uploads/` con un nombre generado; el texto extraído se guarda en la base de datos.
- Los PDF escaneados (solo imagen) se aceptan, pero su texto sale vacío: el OCR queda para más adelante.
- Las tablas se crean al arrancar. Más adelante se sustituirá por migraciones.
- La IA solo interpreta texto: cada requisito lleva una cita literal y se comprueba que aparece en el documento (`quote_verified`). La decisión final es de una persona (`review_status`).
- Los tests de IA usan un cliente falso: no llaman a la API ni cuestan nada.
- Embeddings: `fastembed` con `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensiones, corre en CPU). Solo "lee" unos 128 tokens por fragmento, por eso se trocea en fragmentos de unos 450 caracteres. Si la calidad de búsqueda no basta, se puede pasar a un modelo mayor (cambiando `EMBEDDING_MODEL` y la dimensión de la columna).
- Los tests usan embeddings falsos e IA falsa. Para correr TODA la batería contra PostgreSQL + pgvector reales: `TEST_DATABASE_URL=postgresql+psycopg://usuario:clave@localhost:5432/tfm_test python -m pytest` (esa base de datos se vacía en cada test; no uses la de desarrollo).
- Contraste: se envían a la IA hasta 5 fragmentos por requisito y 10 requisitos por llamada. Solo se aceptan citas de fragmentos que se le dieron; "cumple" o "parcial" sin cita válida pasan a "brecha". Si la IA se deja algún requisito, queda como "sin evaluar".
