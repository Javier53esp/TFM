# data/demo

Datos de demostración: pliegos públicos y un pequeño corpus corporativo **ficticio**.
No subir aquí documentación real ni confidencial.

## Archivos

- `pliego_ficticio_gestion_documental.pdf`: pliego **inventado** de 2 páginas (6 requisitos técnicos, 2 de equipo, 3 entregables, plazos, presupuesto y criterios). Sirve para probar la subida y la extracción de texto sin usar documentación real.

## Cargarlos en la aplicación

Con la aplicación en marcha, desde `backend` y con el entorno activado: `python -m app.ai.load_demo` (o `python -m app.ai.load_demo http://localhost:8080/api` si se usa Docker). Pide correo y contraseña de un usuario existente, sube los cinco documentos de `empresa/` como conocimiento corporativo y crea una oportunidad con el pliego ficticio.
