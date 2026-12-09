# backend

API con FastAPI (fases 1 y 2).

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

Notas:
- La configuración se lee del `.env` de la raíz (variables `POSTGRES_*`). Si el backend corre fuera de Docker, el host es `localhost`.
- Los PDF se guardan en `data/uploads/` con un nombre generado; el texto extraído se guarda en la base de datos.
- Los PDF escaneados (solo imagen) se aceptan, pero su texto sale vacío: el OCR queda para más adelante.
- Las tablas se crean al arrancar. Más adelante se sustituirá por migraciones.
- La IA solo interpreta texto: cada requisito lleva una cita literal y se comprueba que aparece en el documento (`quote_verified`). La decisión final es de una persona (`review_status`).
- Los tests de IA usan un cliente falso: no llaman a la API ni cuestan nada.
