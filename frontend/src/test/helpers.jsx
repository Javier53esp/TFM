import { render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

/** Falso backend: `routes` es { "GET /ruta": respuesta | función(body) }. Devuelve el mock y las llamadas. */
export function mockBackend(routes) {
  const calls = [];
  const fetchMock = vi.fn(async (url, options = {}) => {
    const method = options.method ?? "GET";
    const path = String(url).replace(/^\/api/, "");
    calls.push({ method, path, body: options.body });
    const key = Object.keys(routes).find((k) => {
      const [m, p] = k.split(" ");
      return m === method && (path === p || path.startsWith(p + "?"));
    });
    if (!key) return new Response(JSON.stringify({ detail: `sin ruta ${method} ${path}` }), { status: 404 });
    const handler = routes[key];
    const out = typeof handler === "function" ? handler(options.body) : handler;
    if (out instanceof Response) return out;
    return new Response(out === null ? null : JSON.stringify(out), { status: out === null ? 204 : 200, headers: { "Content-Type": "application/json" } });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, fetchMock };
}

export function renderAt(path, element, routePath) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path={routePath} element={element} />
      </Routes>
    </MemoryRouter>
  );
}

export const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
