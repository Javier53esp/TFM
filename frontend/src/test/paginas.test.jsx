import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Conocimiento from "../pages/Conocimiento.jsx";
import Oportunidades from "../pages/Oportunidades.jsx";
import StatusChip from "../components/StatusChip.jsx";
import SummaryBar from "../components/SummaryBar.jsx";
import { render } from "@testing-library/react";
import { mockBackend, renderAt } from "./helpers.jsx";

afterEach(() => vi.unstubAllGlobals());

describe("oportunidades", () => {
  it("lista las oportunidades y crea una nueva", async () => {
    let list = [{ id: 1, name: "Licitación A", client: "Cliente SA", created_at: "" }];
    const { calls } = mockBackend({
      "GET /opportunities": () => list,
      "POST /opportunities": (body) => { const o = { id: 2, ...JSON.parse(body), created_at: "" }; list = [...list, o]; return o; },
    });
    renderAt("/", <Oportunidades />, "/");
    expect(await screen.findByText("Licitación A")).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("Nombre"), "Licitación B");
    await userEvent.click(screen.getByRole("button", { name: "Crear oportunidad" }));
    expect(await screen.findByText("Licitación B")).toBeInTheDocument();
    expect(JSON.parse(calls.find((c) => c.method === "POST").body)).toEqual({ name: "Licitación B", client: null });
  });

  it("muestra el error si el backend no responde", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("x"); }));
    renderAt("/", <Oportunidades />, "/");
    expect(await screen.findByRole("alert")).toHaveTextContent(/backend/);
  });
});

describe("conocimiento corporativo", () => {
  it("busca y enseña los fragmentos con su fuente y similitud", async () => {
    mockBackend({
      "GET /knowledge/documents": [{ id: 1, title: "Certificaciones", category: "certificacion", filename: "c.md", size_bytes: 1, chunk_count: 2 }],
      "GET /knowledge/search": [{ chunk_id: 5, document_id: 1, document_title: "Certificaciones", category: "certificacion", position: 0, text: "ISO 27001 en vigor", score: 0.8123 }],
    });
    renderAt("/conocimiento", <Conocimiento />, "/conocimiento");
    expect(await screen.findByText(/2 fragmentos/)).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText(/¿Qué quieres saber/), "certificación ISO");
    await userEvent.click(screen.getByRole("button", { name: "Buscar" }));
    expect(await screen.findByText("ISO 27001 en vigor")).toBeInTheDocument();
    expect(screen.getByText("Similitud 81 %")).toBeInTheDocument();
  });

  it("no borra si el usuario cancela la confirmación", async () => {
    const { calls } = mockBackend({
      "GET /knowledge/documents": [{ id: 1, title: "Doc", category: "otro", filename: "d.md", size_bytes: 1, chunk_count: 1 }],
    });
    vi.stubGlobal("confirm", vi.fn(() => false));
    vi.spyOn(window, "confirm").mockReturnValue(false);
    renderAt("/conocimiento", <Conocimiento />, "/conocimiento");
    await userEvent.click(await screen.findByRole("button", { name: /Documentos de conocimiento/ }));
    await userEvent.click(await screen.findByRole("button", { name: "Borrar" }));
    await waitFor(() => expect(window.confirm).toHaveBeenCalled());
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);
  });
});

describe("componentes", () => {
  it("el estado se muestra con texto, no solo con color", () => {
    render(<StatusChip status="brecha" />);
    expect(screen.getByText(/Brecha/)).toBeInTheDocument();
  });

  it("el resumen no se muestra sin requisitos", () => {
    const { container } = render(<SummaryBar summary={{ total: 0, cumple: 0, parcial: 0, brecha: 0, sin_evaluar: 0, brechas_obligatorias: 0 }} />);
    expect(container).toBeEmptyDOMElement();
  });
});
