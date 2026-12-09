import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "../api.js";
import { json } from "./helpers.jsx";

afterEach(() => vi.unstubAllGlobals());

describe("cliente de la API", () => {
  it("devuelve el JSON de una respuesta correcta", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json([{ id: 1 }])));
    expect(await api.listOpportunities()).toEqual([{ id: 1 }]);
  });

  it("usa el mensaje 'detail' del backend en los errores", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ detail: "No hay conocimiento" }, 409)));
    await expect(api.assessRequirements(1)).rejects.toMatchObject({ message: "No hay conocimiento", status: 409 });
  });

  it("resume los errores de validación (422) de FastAPI", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ detail: [{ msg: "Field required" }, { msg: "Otro" }] }, 422)));
    await expect(api.createOpportunity({})).rejects.toThrow("Field required; Otro");
  });

  it("explica que el backend no está arrancado si falla la conexión", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
    const error = await api.listOpportunities().catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toMatch(/backend/);
  });

  it("trata 204 como éxito sin cuerpo", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(null, { status: 204 })));
    expect(await api.deleteKnowledge(3)).toBeNull();
  });

  it("sube archivos como multipart con sus campos", async () => {
    const fetchMock = vi.fn(async () => json({ id: 1 }));
    vi.stubGlobal("fetch", fetchMock);
    await api.uploadKnowledge(new File(["x"], "a.md"), { title: "T", category: "perfil" });
    const [, options] = fetchMock.mock.calls[0];
    expect(options.body).toBeInstanceOf(FormData);
    expect(options.body.get("category")).toBe("perfil");
    expect(options.body.get("title")).toBe("T");
    expect(options.body.get("file").name).toBe("a.md");
  });
});
