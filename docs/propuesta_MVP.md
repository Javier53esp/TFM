# Propuesta de MVP – Plataforma inteligente para ofertas comerciales

> **Documento histórico.** Refleja el plan inicial del proyecto, tal como se planteó antes de construirlo. El estado actual (funciones, instalación y decisiones de diseño) está en el [README](../README.md) y en [arquitectura.md](arquitectura.md).

Borrador inicial del plan. Stack definitivo desde el principio (FastAPI, PostgreSQL + pgvector, React, JWT, Docker), añadiendo una pieza cada vez.

## 1. Objetivo del MVP

Que una persona suba el pliego de una licitación y obtenga una tabla de requisitos extraídos con IA, cada uno contrastado con la documentación corporativa y clasificado como **cumple / cumple en parte / brecha**, citando siempre la fuente (documento y fragmento). Un humano revisa y corrige el resultado.

Queda fuera del MVP (fases posteriores): viabilidad económica, mejoras de la oferta, histórico por cliente y roles avanzados.

## 2. Fases (de menos a más)

| Fase | Contenido | Resultado visible |
|---|---|---|
| 0 | Repositorio, estructura, README, `.gitignore`, `.env.example`, Docker solo para PostgreSQL + pgvector | Base de datos arrancando con un comando |
| 1 | Backend FastAPI: crear oportunidad, subir PDF, extraer texto | Probar en `/docs` que un PDF se guarda y se lee |
| 2 | Extracción de requisitos con LLM (salida estructurada en JSON) | Lista de requisitos por pliego en `/docs` |
| 3 | Conocimiento corporativo: cargar documentos, trocear, embeddings en pgvector, búsqueda semántica | Buscar una capacidad y ver fragmentos con fuente |
| 4 | Contraste requisito vs. conocimiento (RAG) con clasificación y cita | Tabla cumple / parcial / brecha |
| 5 | Frontend React: login, oportunidades, subida, tabla de resultados, validación humana | Aplicación usable de extremo a extremo |
| 6 | JWT y roles, usuario demo, Docker de toda la app, instalación reproducible | Entrega del MVP |

## 3. Criterios de aceptación

1. Se puede subir un pliego en PDF y se guarda asociado a una oportunidad.
2. El sistema extrae los requisitos y los muestra en una lista editable.
3. Cada recomendación o clasificación cita el documento y fragmento de origen; si no hay fuente, se indica "sin evidencia".
4. El usuario puede aceptar o corregir cada resultado (control humano).
5. Con 3 a 5 pliegos de prueba etiquetados a mano, se mide cuántos requisitos se extraen correctamente (objetivo inicial a acordar, por ejemplo 80 % de cobertura).
6. Cualquier persona puede arrancar el proyecto siguiendo el README con Docker y el usuario demo.
7. Los cálculos y las reglas no dependen del LLM; solo la interpretación y la recuperación.

## 4. Estructura inicial del repositorio

```
backend/        FastAPI (app/, routers, servicios, modelos)
ai/             prompts, extracción de requisitos, RAG, evaluación
database/       modelos, migraciones (Alembic), init de pgvector
frontend/       React (a partir de la fase 5)
tests/          pruebas unitarias e integración
docs/           decisiones, modelo de datos, memoria del TFM
data/demo/      pliegos y documentos corporativos ficticios
docker-compose.yml
.env.example
.gitignore
README.md
```

## 5. Datos de prueba

- 3 a 5 pliegos reales y públicos (por ejemplo, de la Plataforma de Contratación del Sector Público), con sus requisitos marcados a mano en un archivo de referencia.
- Un pequeño corpus corporativo ficticio (metodología, servicios, referencias, perfiles).

## 6. Decisiones pendientes

- Qué LLM y proveedor se usará, y el presupuesto mensual de API.
- Librería de extracción de PDF y si se hará OCR para escaneados.
- Modelo de embeddings.
- Si el repositorio será público o privado (el README actual incluye datos personales).
- Roles previstos (por ejemplo, administrador y comercial).

## 7. Riesgos

- Alcance: mantener los módulos 5.5 y 5.7 fuera hasta cerrar el flujo principal.
- Tiempo disponible: cada fase está pensada para completarse en pocas sesiones.
- Calidad del PDF: tablas y escaneados pueden degradar la extracción.
- Coste de API: limitar el tamaño de los pliegos de prueba.
