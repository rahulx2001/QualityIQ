// Centralized API client. All dashboard→backend calls go through here.
// The X-API-Key header is added on every request; the token is set
// via Vite env (VITE_API_KEY) with a dev fallback.
//
// Production:  VITE_API_KEY, VITE_API_BASE (set at build time)
// Local dev:   Vite on :8787 proxies /api -> backend :8000; empty base = same-origin.

const API_BASE = import.meta.env.VITE_API_BASE || "";
const API_KEY =
  import.meta.env.VITE_API_KEY ||
  (import.meta.env.DEV ? "devkey" : "");

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === "string" ? detail : `HTTP ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request(path, init = {}) {
  const headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json",
    ...(init.headers || {}),
  };
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  const text = await res.text();
  const body = text ? safeJson(text) : undefined;
  if (!res.ok) {
    throw new ApiError(res.status, body?.detail ?? body ?? text);
  }
  return body;
}

function safeJson(s) {
  try {
    return JSON.parse(s);
  } catch {
    return s;
  }
}

export const api = {
  get: (path) => request(path, { method: "GET" }),
  post: (path, body) =>
    request(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    }),
  put: (path, body) =>
    request(path, {
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    }),
  del: (path) => request(path, { method: "DELETE" }),
};

// ── Typed shortcuts for the most-used endpoints ─────────────────────

export const endpoints = {
  // Qubot v3 grounded analytics: POST /api/ask -> QubotAnswer (the real omnibox path).
  ask: (question) => api.post("/api/ask", { question }),
  askFollowup: (planId, followup) =>
    api.post("/api/ask/followup", { plan_id: planId, followup }),
  agents: () => api.get("/api/v1/agents"),
  agentDecide: (name, subject) =>
    api.post(`/api/v1/agents/${name}/decide`, subject),
  agentOverride: (name, ledgerId, reason) =>
    api.post(
      `/api/v1/agents/${name}/override?ledger_id=${encodeURIComponent(ledgerId)}`,
      { reason },
    ),
  clusters: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).map(([k, v]) => [k, String(v)]),
    ).toString();
    return api.get(`/api/v1/clusters${qs ? `?${qs}` : ""}`);
  },
  qualityAlerts: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).map(([k, v]) => [k, String(v)]),
    ).toString();
    return api.get(`/api/v1/quality/alerts${qs ? `?${qs}` : ""}`);
  },
  ledger: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).map(([k, v]) => [k, String(v)]),
    ).toString();
    return api.get(`/api/v1/ledger${qs ? `?${qs}` : ""}`);
  },
  overrideRate: (agent, windowDays = 30) =>
    api.get(`/api/v1/ledger/override-rate/${agent}?window_days=${windowDays}`),
  mlStatus: () => api.get("/api/v1/ml/status"),
  health: () => api.get("/health"),

  // ── Knowledge Graph (TASK 5) ────────────────────────────────────
  kgStats: () => api.get("/api/v1/kg/stats"),
  kgRebuild: (force = true) =>
    api.post(`/api/v1/kg/rebuild?force=${force}&source=dashboard`),
  kgSameBatchFailure: (batchId, limit = 10) =>
    api.get(
      `/api/v1/kg/same-batch-failure?batch_id=${encodeURIComponent(batchId)}&limit=${limit}`,
    ),
  kgTechnicianEfficacy: (windowDays = 365, limit = 50) =>
    api.get(
      `/api/v1/kg/technician-efficacy?window_days=${windowDays}&limit=${limit}`,
    ),
  kgSupplierQuality: (supplierId, limit = 25) =>
    api.get(
      `/api/v1/kg/supplier-quality?supplier_id=${encodeURIComponent(supplierId)}&limit=${limit}`,
    ),
  kgWarrantyFraudRings: (limit = 25) =>
    api.get(`/api/v1/kg/warranty-fraud-rings?limit=${limit}`),
  kgCrossCustomerPrediction: (productSku, component, symptomId, limit = 10) => {
    const qs = new URLSearchParams({
      product_sku: productSku,
      component,
      limit: String(limit),
    });
    if (symptomId) qs.set("symptom_id", symptomId);
    return api.get(`/api/v1/kg/cross-customer-prediction?${qs.toString()}`);
  },
};
