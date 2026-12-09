# backend

API con FastAPI (fase 1).

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Comprobación de estado |
| POST | `/opportunities` | Crear oportunidad (`name`, `client` opcional) |
| GET | `/opportunities` | Listar oportunidades |
| GET | `/opportunities/{id}` | Ver una oportunidad |
| POST | `/opportunities/{id}/documents` | Subir un PDF y extraer su texto |
| GET | `/opportunities/{id}/documents` | Listar documentos de la oportunidad |
| GET | `/documents/{id}` | Ver un documento con su texto extraído |

Notas:
- La configuración se lee del `.env` de la raíz (variables `POSTGRES_*`). Si el backend corre fuera de Docker, el host es `localhost`.
- Los PDF se guardan en `data/uploads/` con un nombre generado; el texto extraído se guarda en la base de datos.
- Los PDF escaneados (solo imagen) se aceptan, pero su texto sale vacío: el OCR queda para más adelante.
- Las tablas se crean al arrancar. Más adelante se sustituirá por migraciones.
