import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App.jsx";
import { AuthProvider } from "../auth.jsx";
import { api } from "../api.js";
import { getToken } from "../session.js";
import { json, mockBackend } from "./helpers.jsx";

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});
beforeEach(() => localStorage.clear());

const ana = { id: 2, email: "ana@example.com", name: "Ana", role: "user", active: true };
const admin = { id: 1, email: "admin@example.com", name: "Admin", role: "admin", active: true };

function renderApp() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("sesión", () => {
  it("sin sesión muestra el login y no llama a la API de datos", async () => {
    const { calls } = mockBackend({});
    renderApp();
    expect(await screen.findByRole("button", { name: "Entrar" })).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });

  it("el login explica de qué trata la aplicación", async () => {
    mockBackend({});
    renderApp();
    expect(await screen.findByText("Extrae los requisitos del pliego")).toBeInTheDocument();
    expect(screen.getByText("Propone mejoras de la oferta")).toBeInTheDocument();
  });

  it("inicia sesión, guarda el token y manda la cabecera Authorization", async () => {
    const { calls, fetchMock } = mockBackend({
      "POST /auth/login": { access_token: "tok123", token_type: "bearer", user: ana },
      "GET /opportunities": [],
    });
    renderApp();
    await userEvent.type(await screen.findByLabelText("Correo"), "ana@example.com");
    await userEvent.type(screen.getByLabelText("Contraseña"), "una-contraseña-larga");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Ana")).toBeInTheDocument();
    expect(getToken()).toBe("tok123");
    await waitFor(() => expect(calls.some((c) => c.path === "/opportunities")).toBe(true));
    const dataCall = fetchMock.mock.calls.find(([url]) => url === "/api/opportunities");
    expect(dataCall[1].headers.Authorization).toBe("Bearer tok123");
    expect(screen.queryByRole("link", { name: "Usuarios" })).not.toBeInTheDocument();
  });

  it("muestra el error de credenciales incorrectas", async () => {
    mockBackend({ "POST /auth/login": () => json({ detail: "Correo o contraseña incorrectos." }, 401) });
    renderApp();
    await userEvent.type(await screen.findByLabelText("Correo"), "ana@example.com");
    await userEvent.type(screen.getByLabelText("Contraseña"), "mala");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByText("Correo o contraseña incorrectos.")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });

  it("recupera la sesión guardada y los administradores ven Usuarios", async () => {
    localStorage.setItem("tfm_token", "guardado");
    mockBackend({ "GET /auth/me": admin, "GET /opportunities": [] });
    renderApp();
    expect(await screen.findByRole("link", { name: "Usuarios" })).toBeInTheDocument();
  });

  it("si el backend dice que la sesión caducó, vuelve al login", async () => {
    localStorage.setItem("tfm_token", "caducado");
    mockBackend({
      "GET /auth/me": ana,
      "GET /opportunities": () => json({ detail: "Sesión no válida o caducada." }, 401),
    });
    renderApp();
    expect(await screen.findByRole("button", { name: "Entrar" })).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });

  it("salir borra el token", async () => {
    localStorage.setItem("tfm_token", "tok");
    mockBackend({ "GET /auth/me": ana, "GET /opportunities": [] });
    renderApp();
    await userEvent.click(await screen.findByRole("button", { name: "Salir" }));
    expect(await screen.findByRole("button", { name: "Entrar" })).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });
});

describe("api", () => {
  it("un 401 en el login no se confunde con una sesión caducada", async () => {
    mockBackend({ "POST /auth/login": () => json({ detail: "Correo o contraseña incorrectos." }, 401) });
    await expect(api.login("a@b.c", "x")).rejects.toThrow("Correo o contraseña incorrectos.");
  });
});
