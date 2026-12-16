// Keep requests same-origin locally (through Vite) and on Vercel (through Services).
const configuredApiRoot = window.APP_CONFIG?.API_BASE_URL || import.meta.env.VITE_API_BASE_URL || "/api";
const API_ROOT = configuredApiRoot.replace(/\/$/, "");

export function getTokens() {
  return {
    access: sessionStorage.getItem("fitcore_access"),
    refresh: sessionStorage.getItem("fitcore_refresh"),
    user: JSON.parse(sessionStorage.getItem("fitcore_user") || "null"),
  };
}

export function saveSession(data) {
  sessionStorage.setItem("fitcore_access", data.access);
  sessionStorage.setItem("fitcore_refresh", data.refresh);
  sessionStorage.setItem("fitcore_user", JSON.stringify(data.user));
}

export function clearSession() {
  sessionStorage.removeItem("fitcore_access");
  sessionStorage.removeItem("fitcore_refresh");
  sessionStorage.removeItem("fitcore_user");
}

let refreshInFlight;
async function refreshAccess() {
  const refresh = sessionStorage.getItem("fitcore_refresh");
  if (!refresh) throw new Error("Your session ended. Please sign in again.");
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${API_ROOT}/auth/refresh/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh }),
    }).then(async response => {
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Your session ended. Please sign in again.");
      saveSession(data);
      return data.access;
    }).finally(() => { refreshInFlight = null; });
  }
  return refreshInFlight;
}

function errorMessage(data, fallback) {
  if (data.detail) return data.detail;
  if (typeof data === "string") return data;
  return Object.entries(data || {}).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : typeof value === "object" ? JSON.stringify(value) : value}`).join(" · ") || fallback;
}

export async function api(path, options = {}, retried = false) {
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  const headers = { ...(isFormData ? {} : { "Content-Type": "application/json" }), ...(options.headers || {}) };
  const token = sessionStorage.getItem("fitcore_access");
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${API_ROOT}${path.startsWith("/") ? path : `/${path}`}`, { ...options, headers });
  } catch {
    throw new Error("Could not reach the gym service. Check the API URL and server status.");
  }
  if (response.status === 401 && token && !retried && !path.startsWith("/auth/")) {
    const role = getTokens().user?.role;
    try {
      await refreshAccess();
      return api(path, options, true);
    } catch {
      clearSession();
      window.location.assign(role === "admin" ? "/login/admin" : "/login/member");
      throw new Error("Your session ended. Please sign in again.");
    }
  }
  if (response.status === 204) return null;
  const responseText = await response.text();
  let data = {};
  try { data = responseText ? JSON.parse(responseText) : {}; }
  catch { data = responseText; }
  if (!response.ok) {
    const fallback = response.status >= 500
      ? `The server failed while processing ${options.method || "GET"} ${path} (${response.status}). Check the Django server logs for the traceback.`
      : `Request failed (${response.status}).`;
    throw new Error(errorMessage(data, fallback));
  }
  return data;
}

export async function logout() {
  const { refresh } = getTokens();
  try { await api("/auth/logout/", { method: "POST", body: JSON.stringify({ refresh }) }); } catch { /* local sign-out still proceeds */ }
  clearSession();
}

export const apiRoot = API_ROOT;
