# frontend

Interfaz web en React (Vite). Pantallas:

- **Oportunidades**: crear y listar oportunidades.
- **Oportunidad**: subir pliegos en PDF.
- **Documento**: extraer requisitos con IA, revisarlos (aceptar, rechazar), contrastarlos con el conocimiento de la empresa y corregir el resultado. Cada requisito muestra su cita literal y avisa si la cita no se encuentra en el pliego.
- **Conocimiento corporativo**: subir documentos de la empresa, borrarlos y buscar por significado.

## Ejecutar

Requisitos: [Node.js](https://nodejs.org) 20 o superior (versión LTS) y el backend arrancado (`uvicorn app.main:app --reload` en la carpeta `backend`). La web pide iniciar sesión: el primer administrador se define en `.env` (ver el README principal, sección 3).

```powershell
cd frontend
npm install
npm run dev
```

Abre <http://localhost:5173>. En desarrollo, las llamadas a `/api` se reenvían a `http://localhost:8000` (ver `vite.config.js`), así que no hace falta configurar nada más.

## Tests y compilación

```powershell
npm test         # tests con Vitest y Testing Library (el backend se simula)
npm run build    # compila para producción en dist/
```

## Estructura

- `src/api.js`: todas las llamadas al backend y su gestión de errores.
- `src/hooks.js`: `useFetch` (cargar datos) y `useAction` (botones con "trabajando" y errores).
- `src/pages/`: una pantalla por archivo.
- `src/components/`: piezas reutilizables (estado de contraste, resumen).
- `src/test/`: tests.

Todavía no hay inicio de sesión: llegará con la fase de autenticación (JWT y roles).
