// Use Vite's same-origin proxy locally to avoid host-name and CORS mismatches.
const configuredApiRoot = window.APP_CONFIG?.API_BASE_URL || import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? "/api" : "");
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
  return Object.entries(data || {}).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : value}`).join(" · ") || fallback;
}

export async function api(path, options = {}, retried = false) {
  if (!API_ROOT) throw new Error("The production Django API URL is missing. In Vercel, set VITE_API_BASE_URL to your deployed backend URL ending in /api, then redeploy the frontend.");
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
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(errorMessage(data, `Request failed (${response.status}).`));
  return data;
}

export async function logout() {
  const { refresh } = getTokens();
  try { await api("/auth/logout/", { method: "POST", body: JSON.stringify({ refresh }) }); } catch { /* local sign-out still proceeds */ }
  clearSession();
}

export const apiRoot = API_ROOT;
