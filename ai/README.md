# ai

Prompts, extracción de requisitos y RAG. Se empieza en la fase 2.

El código de IA vive en `backend/app/ai/` (así se importa directamente desde la API):
- `extractor.py`: extracción de requisitos con la API de Anthropic (salida estructurada) y comprobación de que cada cita existe en el pliego.
- `cli.py`: prueba rápida desde la terminal con un PDF.
- `embeddings.py`: embeddings locales (fastembed) y troceado de textos.
- `load_demo.py`: carga el corpus ficticio de `data/demo/empresa` en la API.
