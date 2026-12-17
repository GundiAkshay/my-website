const TOKEN_KEY = "websentinel.token.v1";

export function getToken() {
  try {
    return window.localStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function setToken(token) {
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage can be disabled; the session simply won't persist */
  }
}

export function clearToken() {
  setToken("");
}

export class ApiError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

function extractMessage(status, detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0];
    if (first?.msg) return `${first.loc?.slice(1).join(".") || "field"}: ${first.msg}`;
    return JSON.stringify(first);
  }
  if (detail && typeof detail === "object") {
    if (detail.message) return detail.message;
    return JSON.stringify(detail);
  }
  if (status === 401) return "Your session has expired. Sign in again.";
  if (status === 403) return "You do not have access to this resource.";
  if (status === 404) return "Not found.";
  if (status === 409) return "That action conflicts with the current state.";
  if (status === 429) return "Too many attempts. Wait a moment and try again.";
  return `Request failed with status ${status}`;
}

export async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth ? getToken() : "";
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    throw new ApiError(
      "Cannot reach the WebSentinel API. Check your connection and try again shortly.",
      0,
      String(error)
    );
  }

  if (response.status === 401 && token) {
    clearToken();
    try {
      window.dispatchEvent(new Event("websentinel:unauthorized"));
    } catch {
      /* non-browser context */
    }
  }

  const text = await response.text();
  let payload = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = text;
    }
  }

  if (!response.ok) {
    const detail = payload && typeof payload === "object" ? payload.detail : payload;
    throw new ApiError(extractMessage(response.status, detail), response.status, detail);
  }

  return payload;
}

export const api = {
  // system
  health: () => request("/health", { auth: false }),
  systemStatus: () => request("/system/status", { auth: false }),

  // auth
  authStatus: () => request("/auth/status", { auth: false }),
  bootstrap: (payload) => request("/auth/bootstrap", { method: "POST", body: payload, auth: false }),
  register: (payload) => request("/auth/register", { method: "POST", body: payload, auth: false }),
  login: (payload) => request("/auth/login", { method: "POST", body: payload, auth: false }),
  me: () => request("/auth/me"),
  listApiKeys: () => request("/auth/api-keys"),
  createApiKey: (name) => request("/auth/api-keys", { method: "POST", body: { name } }),

  // branding (public read, admin-only write)
  branding: () => request("/branding", { auth: false }),
  updateBranding: (payload) =>
    request("/admin/branding", { method: "PUT", body: payload }),
  docsToken: () => request("/admin/docs-token", { method: "POST" }),

  // editable site copy ("whole data"; public read, admin-only write)
  content: () => request("/content", { auth: false }),
  updateContent: (payload) =>
    request("/admin/content", { method: "PUT", body: payload }),

  // sites
  listSites: () => request("/sites"),
  addSite: (url, label = "") =>
    request("/sites", { method: "POST", body: { url, label } }),
  addLabSites: () => request("/sites/lab", { method: "POST" }),
  getSite: (id) => request(`/sites/${id}`),
  deleteSite: (id) => request(`/sites/${id}`, { method: "DELETE" }),
  siteInstructions: (id) => request(`/sites/${id}/instructions`),
  verifySite: (id, method = "auto") =>
    request(`/sites/${id}/verify`, { method: "POST", body: { method } }),

  // scans
  listScans: (siteId, limit = 50) => request(`/sites/${siteId}/scans?limit=${limit}`),
  latestScan: (siteId) => request(`/sites/${siteId}/latest`),
  scanSite: (siteId) =>
    request("/scans", { method: "POST", body: { site_id: siteId, trigger: "manual" } }),
  runAllScans: () => request("/scans/run-all", { method: "POST" }),
  runAllStatus: (jobId) => request(`/scans/jobs/${jobId}`),
  getScan: (scanId) => request(`/scans/${scanId}`),

  // dashboard
  summary: () => request("/dashboard/summary"),

  // reports
  reportForScan: (scanId) => request(`/reports/scan/${scanId}`),
  reportForSite: (siteId) => request(`/reports/${siteId}`),
};
