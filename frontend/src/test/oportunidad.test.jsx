import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Oportunidad from "../pages/Oportunidad.jsx";
import { mockBackend, renderAt } from "./helpers.jsx";

afterEach(() => vi.unstubAllGlobals());

const economics = (price) => ({
  inputs: { price, contingency_pct: 0, target_margin_pct: 15, min_margin_pct: 5, lines: [{ concept: "Equipo", category: "personal", amount: 800 }] },
  results: { direct_cost: 800, contingency: 0, total_cost: 800, margin: price ? price - 800 : null, margin_pct: price ? 20 : null, price_for_target_margin: 941.18, verdict: price ? "viable" : "sin_precio", scenarios: price ? [{ name: "Base", cost: 800, price, margin: 200, margin_pct: 20, verdict: "viable" }] : [], by_category: {} },
  mandatory_gaps: 2,
});

function backend(extra = {}) {
  return mockBackend({
    "GET /opportunities/1": { id: 1, name: "Licitación A", client: "Cliente SA", created_at: "" },
    "GET /opportunities/1/documents": [],
    "GET /opportunities/1/result": { status: "en_preparacion", amount: null, notes: "" },
    "GET /opportunities/1/history": {
      client: "Cliente SA",
      stats: { total: 2, ganadas: 1, perdidas: 1, success_rate: 50 },
      items: [{ opportunity_id: 7, name: "Oferta previa", created_at: "", status: "ganada", amount: 1000, notes: "Buen precio", documents: [], reusable_texts: 1 }],
    },
    "GET /opportunities/7/offer-texts": [{ document: "p.pdf", code: "RT-1", requirement: "Cifrado", offer_text: "Texto previo", human_modified: false }],
    "GET /opportunities/1/economics": economics(null),
    ...extra,
  });
}

describe("página de oportunidad: histórico y viabilidad", () => {
  it("muestra el histórico del cliente y los textos reutilizables", async () => {
    backend();
    renderAt("/oportunidades/1", <Oportunidad />, "/oportunidades/:id");
    expect(await screen.findByText("Oferta previa")).toBeInTheDocument();
    expect(screen.getByText(/no la actual/)).toBeInTheDocument();
    expect(screen.getByText("50 %")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Ver textos reutilizables/ }));
    expect(await screen.findByText("Texto previo")).toBeInTheDocument();
  });

  it("indica que hay que pulsar el nombre del pliego cuando hay documentos", async () => {
    backend({ "GET /opportunities/1/documents": [{ id: 5, filename: "pliego.pdf", page_count: 2 }] });
    renderAt("/oportunidades/1", <Oportunidad />, "/oportunidades/:id");
    expect(await screen.findByText(/Pulsa el nombre de un pliego/)).toBeInTheDocument();
  });

  it("explica los campos con una ayuda contextual sin cambiar su etiqueta", async () => {
    backend();
    renderAt("/oportunidades/1", <Oportunidad />, "/oportunidades/:id");
    const importe = await screen.findByLabelText("Importe ofertado (€)");
    expect(importe.closest("label").querySelector(".ayuda")).toHaveAttribute("data-ayuda", expect.stringContaining("no se rellena con el cálculo"));
    expect((await screen.findByLabelText("Precio de la oferta (€)")).closest("label").querySelector(".ayuda")).toHaveAttribute("data-ayuda");
  });

  it("guarda el estado de la oferta", async () => {
    const { calls } = backend({ "PUT /opportunities/1/result": (b) => JSON.parse(b) });
    renderAt("/oportunidades/1", <Oportunidad />, "/oportunidades/:id");
    await userEvent.selectOptions(await screen.findByLabelText("Estado de la oferta"), "perdida");
    await userEvent.click(screen.getByRole("button", { name: "Guardar estado" }));
    await waitFor(() => expect(calls.find((c) => c.method === "PUT")).toBeTruthy());
    expect(JSON.parse(calls.find((c) => c.method === "PUT").body)).toEqual({ status: "perdida", amount: null, notes: "" });
  });

  it("calcula la viabilidad con los datos guardados y avisa de las brechas", async () => {
    const { calls } = backend({ "PUT /opportunities/1/economics": () => economics(1000) });
    renderAt("/oportunidades/1", <Oportunidad />, "/oportunidades/:id");
    expect(await screen.findByText(/2 brecha\(s\) en requisitos obligatorios/)).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Precio de la oferta (€)"), "1000");
    await userEvent.click(screen.getByRole("button", { name: "Guardar y calcular" }));
    expect(await screen.findByText("Escenarios")).toBeInTheDocument();
    const put = calls.find((c) => c.method === "PUT");
    expect(JSON.parse(put.body).price).toBe(1000);
    expect(JSON.parse(put.body).lines).toEqual([{ concept: "Equipo", category: "personal", amount: 800 }]);
  });
});
