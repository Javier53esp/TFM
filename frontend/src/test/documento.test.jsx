import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Documento from "../pages/Documento.jsx";
import { mockBackend, renderAt } from "./helpers.jsx";

afterEach(() => vi.unstubAllGlobals());

const doc = { id: 1, opportunity_id: 7, filename: "pliego.pdf", size_bytes: 10, page_count: 2, created_at: "", text: "texto del pliego" };
const req = (over) => ({ id: 1, document_id: 1, code: "RT-05", text: "Certificación ISO 27001", category: "tecnico", mandatory: true, source_quote: "deberá disponer de ISO 27001", quote_verified: true, review_status: "pending", ...over });
const assessment = (over) => ({ id: 10, status: "cumple", justification: "Tiene ISO 27001 desde 2020.", evidence: [{ chunk_id: 3, document_id: 2, document_title: "Certificaciones", text: "ISO 27001 en vigor", score: 0.9 }], human_modified: false, ...over });
const summary = (over) => ({ total: 2, cumple: 1, parcial: 0, brecha: 1, sin_evaluar: 0, brechas_obligatorias: 1, ...over });

function setup(routes) {
  return mockBackend({ "GET /documents/1": doc, "GET /documents/1/requirements": [], "GET /documents/1/assessments": [], "GET /documents/1/assessment-summary": summary({ total: 0, cumple: 0, brecha: 0, brechas_obligatorias: 0 }), "GET /documents/1/improvements": { review: null, recommendations: [] }, ...routes });
}

describe("pantalla de documento", () => {
  it("sin requisitos invita a extraerlos y llama a la API al pulsar", async () => {
    let extracted = false;
    const { calls } = setup({
      "POST /documents/1/extract-requirements": () => { extracted = true; return [req()]; },
      "GET /documents/1/requirements": () => (extracted ? [req()] : []),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");

    expect(await screen.findByText(/Aún no se han extraído requisitos/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Extraer requisitos con IA/ }));

    expect(await screen.findByText("Certificación ISO 27001")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "POST" && c.path.includes("extract-requirements?replace=false"))).toBe(true);
  });

  it("muestra el contraste, el resumen y avisa de las brechas obligatorias", async () => {
    setup({
      "GET /documents/1/requirements": [req(), req({ id: 2, code: "RT-09", text: "OCR de documentos" })],
      "GET /documents/1/assessments": [
        { requirement: req(), assessment: assessment() },
        { requirement: req({ id: 2, code: "RT-09", text: "OCR de documentos" }), assessment: assessment({ id: 11, status: "brecha", justification: "No disponemos de OCR.", evidence: [] }) },
      ],
      "GET /documents/1/assessment-summary": summary(),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");

    expect(await screen.findByText("Tiene ISO 27001 desde 2020.")).toBeInTheDocument();
    expect(screen.getByText("No disponemos de OCR.")).toBeInTheDocument();
    expect(screen.getByText(/1 requisito\(s\) obligatorio\(s\) con brecha/)).toBeInTheDocument();
    expect(screen.getByText(/Sin evidencias en el conocimiento corporativo/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Repetir contraste/ })).toBeEnabled();
  });

  it("avisa cuando la cita de la IA no aparece en el pliego", async () => {
    setup({ "GET /documents/1/requirements": [req({ quote_verified: false })] });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");
    expect(await screen.findByText(/Cita no encontrada en el pliego/)).toBeInTheDocument();
  });

  it("permite rechazar un requisito y corregir un estado", async () => {
    const { calls } = setup({
      "GET /documents/1/requirements": [req()],
      "GET /documents/1/assessments": [{ requirement: req(), assessment: assessment() }],
      "GET /documents/1/assessment-summary": summary({ total: 1, brecha: 0, brechas_obligatorias: 0 }),
      "PATCH /requirements/1": req({ review_status: "rejected" }),
      "PATCH /assessments/10": assessment({ status: "parcial", human_modified: true }),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");
    await screen.findByText("Certificación ISO 27001");

    await userEvent.selectOptions(screen.getByLabelText(/Cambiar el estado del requisito RT-05/), "parcial");
    await waitFor(() => expect(calls.find((c) => c.method === "PATCH" && c.path === "/assessments/10")).toBeTruthy());
    expect(JSON.parse(calls.find((c) => c.path === "/assessments/10").body)).toEqual({ status: "parcial" });

    await userEvent.click(screen.getByRole("button", { name: "Rechazar" }));
    await waitFor(() => expect(calls.find((c) => c.path === "/requirements/1")).toBeTruthy());
    expect(JSON.parse(calls.find((c) => c.path === "/requirements/1").body)).toEqual({ review_status: "rejected" });
  });

  it("enseña el mensaje del backend si falla el contraste", async () => {
    setup({
      "GET /documents/1/requirements": [req()],
      "POST /documents/1/assess-requirements": new Response(JSON.stringify({ detail: "No hay conocimiento corporativo cargado." }), { status: 409 }),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");
    await screen.findByText("Certificación ISO 27001");
    await userEvent.click(screen.getByRole("button", { name: /Contrastar con el conocimiento/ }));
    const alert = await screen.findByRole("alert");
    expect(within(alert).getByText(/No hay conocimiento corporativo cargado/)).toBeInTheDocument();
  });

  it("filtra por estado y por obligatorios, y ofrece descargar el Excel", async () => {
    const r1 = req();
    const r2 = req({ id: 2, code: "RT-09", text: "OCR de documentos", mandatory: false });
    setup({
      "GET /documents/1/requirements": [r1, r2],
      "GET /documents/1/assessments": [
        { requirement: r1, assessment: assessment() },
        { requirement: r2, assessment: assessment({ id: 11, status: "brecha", justification: "No disponemos de OCR.", evidence: [] }) },
      ],
      "GET /documents/1/assessment-summary": summary(),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");
    expect(await screen.findByText("OCR de documentos")).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText(/Estado/), "brecha");
    expect(screen.queryByText("Certificación ISO 27001")).not.toBeInTheDocument();
    expect(screen.getByText("OCR de documentos")).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText(/Estado/), "todos");
    await userEvent.click(screen.getByLabelText(/Solo obligatorios/));
    expect(screen.queryByText("OCR de documentos")).not.toBeInTheDocument();
    expect(screen.getByText(/Mostrando 1 de 2/)).toBeInTheDocument();

    expect(screen.getByRole("button", { name: /Descargar Excel/ })).toBeEnabled();
  });

  it("propone mejoras, las muestra junto al requisito y permite editarlas", async () => {
    let proposed = false;
    const rec = { id: 5, requirement_id: 2, kind: "alianza_o_subcontratacion", risk: "alto", action: "Subcontratar el OCR a un socio.", offer_text: "Texto [COMPLETAR: socio].", human_modified: false };
    const review = { summary: "Viable con riesgos.", inconsistencies: ["RT-05 y RT-06 se contradicen"], differentials: ["Certificaciones vigentes"] };
    const r1 = req();
    const r2 = req({ id: 2, code: "RT-09", text: "OCR de documentos" });
    const { calls } = setup({
      "GET /documents/1/requirements": [r1, r2],
      "GET /documents/1/assessments": [
        { requirement: r1, assessment: assessment() },
        { requirement: r2, assessment: assessment({ id: 11, status: "brecha", justification: "No hay OCR.", evidence: [] }) },
      ],
      "GET /documents/1/assessment-summary": summary(),
      "POST /documents/1/improvements": () => { proposed = true; return { review, recommendations: [rec] }; },
      "GET /documents/1/improvements": () => (proposed ? { review, recommendations: [rec] } : { review: null, recommendations: [] }),
      "PATCH /recommendations/5": () => ({ ...rec, action: "Acción nueva", human_modified: true }),
    });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");

    await userEvent.click(await screen.findByRole("button", { name: /Proponer mejoras de la oferta/ }));
    expect(await screen.findByText("Viable con riesgos.")).toBeInTheDocument();
    expect(screen.getByText("RT-05 y RT-06 se contradicen")).toBeInTheDocument();
    expect(screen.getByText("Certificaciones vigentes")).toBeInTheDocument();
    expect(screen.getByText("Subcontratar el OCR a un socio.")).toBeInTheDocument();
    expect(screen.getByText("Riesgo alto")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "POST" && c.path.includes("improvements?replace=false"))).toBe(true);

    await userEvent.click(screen.getByRole("button", { name: "Editar" }));
    const box = screen.getByLabelText("Acción recomendada");
    await userEvent.clear(box);
    await userEvent.type(box, "Acción nueva");
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(calls.some((c) => c.method === "PATCH" && c.path === "/recommendations/5")).toBe(true));
    expect(JSON.parse(calls.find((c) => c.method === "PATCH").body)).toEqual({ action: "Acción nueva", offer_text: "Texto [COMPLETAR: socio]." });
  });

  it("no ofrece proponer mejoras hasta que haya contraste", async () => {
    setup({ "GET /documents/1/requirements": [req()] });
    renderAt("/documentos/1", <Documento />, "/documentos/:id");
    expect(await screen.findByRole("button", { name: /Proponer mejoras de la oferta/ })).toBeDisabled();
  });
});
