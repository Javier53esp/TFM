// Cliente de la API del backend. Todas las llamadas pasan por aquí.
const BASE = import.meta.env.VITE_API_URL ?? "/api";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE + path, options);
  } catch {
    throw new ApiError("No se puede conectar con el backend. ¿Está arrancado (uvicorn)?", 0);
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
  // Oportunidades y documentos
  listOpportunities: () => request("/opportunities"),
  getOpportunity: (id) => request(`/opportunities/${id}`),
  createOpportunity: (data) => request("/opportunities", json("POST", data)),
  listDocuments: (oppId) => request(`/opportunities/${oppId}/documents`),
  uploadDocument: (oppId, file) => upload(`/opportunities/${oppId}/documents`, file),
  getDocument: (id) => request(`/documents/${id}`),

  // Requisitos y contraste
  extractRequirements: (docId, replace = false) =>
    request(`/documents/${docId}/extract-requirements?replace=${replace}`, { method: "POST" }),
  listRequirements: (docId) => request(`/documents/${docId}/requirements`),
  updateRequirement: (id, data) => request(`/requirements/${id}`, json("PATCH", data)),
  assessRequirements: (docId, replace = false) =>
    request(`/documents/${docId}/assess-requirements?replace=${replace}`, { method: "POST" }),
  listAssessments: (docId) => request(`/documents/${docId}/assessments`),
  exportUrl: (docId) => `${BASE}/documents/${docId}/export.xlsx`,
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
