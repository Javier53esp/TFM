// Cliente de la API del backend. Todas las llamadas pasan por aquí.
import { clearToken, getToken, SESSION_EXPIRED } from "./session.js";

const BASE = import.meta.env.VITE_API_URL ?? "/api";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function withAuth(options) {
  const token = getToken();
  if (!token) return options;
  return { ...options, headers: { ...(options.headers ?? {}), Authorization: `Bearer ${token}` } };
}

async function fetchApi(path, options = {}) {
  try {
    return await fetch(BASE + path, withAuth(options));
  } catch {
    throw new ApiError("No se puede conectar con el backend. ¿Está arrancado (uvicorn)?", 0);
  }
}

async function request(path, options = {}) {
  const res = await fetchApi(path, options);
  if (res.status === 401 && getToken() && path !== "/auth/login") {
    clearToken();
    window.dispatchEvent(new Event(SESSION_EXPIRED));
  }
  if (!res.ok) {
    let message = `Error ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = body.detail.map((d) => d.msg).join("; ");
    } catch {
      /* la respuesta no era JSON: nos quedamos con el mensaje genérico */
    }
    throw new ApiError(message, res.status);
  }
  return res.status === 204 ? null : res.json();
}

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

function upload(path, file, fields = {}) {
  const form = new FormData();
  form.append("file", file);
  Object.entries(fields).forEach(([k, v]) => v && form.append(k, v));
  return request(path, { method: "POST", body: form });
}

export const api = {
  // Sesión y usuarios
  login: (email, password) => request("/auth/login", json("POST", { email, password })),
  me: () => request("/auth/me"),
  listUsers: () => request("/users"),
  createUser: (data) => request("/users", json("POST", data)),
  updateUser: (id, data) => request(`/users/${id}`, json("PATCH", data)),

  // Oportunidades y documentos
  listOpportunities: () => request("/opportunities"),
  getOpportunity: (id) => request(`/opportunities/${id}`),
  createOpportunity: (data) => request("/opportunities", json("POST", data)),
  listDocuments: (oppId) => request(`/opportunities/${oppId}/documents`),
  uploadDocument: (oppId, file) => upload(`/opportunities/${oppId}/documents`, file),
  getDocument: (id) => request(`/documents/${id}`),

  // Histórico por cliente y resultado de la oferta
  getResult: (oppId) => request(`/opportunities/${oppId}/result`),
  saveResult: (oppId, data) => request(`/opportunities/${oppId}/result`, json("PUT", data)),
  getHistory: (oppId) => request(`/opportunities/${oppId}/history`),
  getOfferTexts: (oppId) => request(`/opportunities/${oppId}/offer-texts`),

  // Viabilidad económica
  getEconomics: (oppId) => request(`/opportunities/${oppId}/economics`),
  saveEconomics: (oppId, data) => request(`/opportunities/${oppId}/economics`, json("PUT", data)),

  // Requisitos y contraste
  extractRequirements: (docId, replace = false) =>
    request(`/documents/${docId}/extract-requirements?replace=${replace}`, { method: "POST" }),
  listRequirements: (docId) => request(`/documents/${docId}/requirements`),
  updateRequirement: (id, data) => request(`/requirements/${id}`, json("PATCH", data)),
  assessRequirements: (docId, replace = false) =>
    request(`/documents/${docId}/assess-requirements?replace=${replace}`, { method: "POST" }),
  listAssessments: (docId) => request(`/documents/${docId}/assessments`),

  // Propuesta de mejoras de la oferta
  proposeImprovements: (docId, replace = false) =>
    request(`/documents/${docId}/improvements?replace=${replace}`, { method: "POST" }),
  getImprovements: (docId) => request(`/documents/${docId}/improvements`),
  updateRecommendation: (id, data) => request(`/recommendations/${id}`, json("PATCH", data)),

  // El Excel se pide con la sesión y se descarga desde el navegador.
  downloadExport: async (docId) => {
    const res = await fetchApi(`/documents/${docId}/export.xlsx`);
    if (!res.ok) {
      let message = `Error ${res.status}`;
      try {
        message = (await res.json()).detail ?? message;
      } catch {
        /* sin detalle */
      }
      throw new ApiError(message, res.status);
    }
    const blob = await res.blob();
    const match = /filename\*=UTF-8''([^;]+)/.exec(res.headers.get("Content-Disposition") ?? "");
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = match ? decodeURIComponent(match[1]) : `contraste_${docId}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
  },
  assessmentSummary: (docId) => request(`/documents/${docId}/assessment-summary`),
  updateAssessment: (id, data) => request(`/assessments/${id}`, json("PATCH", data)),

  // Conocimiento corporativo
  listKnowledge: () => request("/knowledge/documents"),
  uploadKnowledge: (file, { title, category }) =>
    upload("/knowledge/documents", file, { title, category }),
  deleteKnowledge: (id) => request(`/knowledge/documents/${id}`, { method: "DELETE" }),
  searchKnowledge: (q, limit = 5) =>
    request(`/knowledge/search?q=${encodeURIComponent(q)}&limit=${limit}`),
};
