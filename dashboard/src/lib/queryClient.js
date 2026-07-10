// TanStack Query client. The dashboard's *only* server-state layer.

import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // The dashboard is operator-facing; revalidation on focus is
      // a feature. Stale-while-revalidate, then revalidate.
      refetchOnWindowFocus: true,
      retry: 1,
      staleTime: 10_000,
    },
    mutations: {
      retry: 0,
    },
  },
});

// Centralized query-key factory. Using this everywhere means a
// single invalidate call refreshes every view that depends on it.
export const qk = {
  agents: ["agents"],
  agent: (name) => ["agent", name],
  clusters: (filters) => ["clusters", filters],
  qualityAlerts: (filters) => ["qualityAlerts", filters],
  ledger: (filters) => ["ledger", filters],
  overrideRate: (agent, window) => ["overrideRate", agent, window],
  mlStatus: ["mlStatus"],
  health: ["health"],
  llmProviders: ["llmProviders"],

  // ── Knowledge Graph (TASK 5) ────────────────────────────────────
  kgStats: ["kg", "stats"],
  kgSameBatchFailure: (batchId) => ["kg", "same-batch", batchId],
  kgTechnicianEfficacy: (windowDays = 365) => [
    "kg",
    "technician-efficacy",
    windowDays,
  ],
  kgSupplierQuality: (supplierId) => ["kg", "supplier-quality", supplierId],
  kgWarrantyFraudRings: ["kg", "warranty-fraud"],
  kgCrossCustomerPrediction: (productSku, component, symptomId) => [
    "kg",
    "cross-customer",
    productSku,
    component,
    symptomId || "any",
  ],
};
