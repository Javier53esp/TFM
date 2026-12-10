// Guarda el token de sesión en este navegador (se pierde al borrar los datos del sitio).
const KEY = "tfm_token";

export const getToken = () => localStorage.getItem(KEY);
export const setToken = (token) => localStorage.setItem(KEY, token);
export const clearToken = () => localStorage.removeItem(KEY);

// Cuando el backend dice "sesión caducada", avisamos a la aplicación para volver al login.
export const SESSION_EXPIRED = "tfm:session-expired";
