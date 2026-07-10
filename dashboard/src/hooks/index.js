// Custom hooks for the dashboard. One file per resource keeps the
// data layer flat and easy to audit.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../lib/api";
import { qk } from "../lib/queryClient";
import { api } from "../lib/api";

// ── Reads ──────────────────────────────────────────────────────────

export function useAgents() {
  return useQuery({
    queryKey: qk.agents,
    queryFn: () => endpoints.agents(),
    staleTime: 60_000,
  });
}

export function useClusters(filters = {}) {
  return useQuery({
    queryKey: qk.clusters(filters),
    queryFn: () => endpoints.clusters(filters),
  });
}

export function useQualityAlerts(filters = {}) {
  return useQuery({
    queryKey: qk.qualityAlerts(filters),
    queryFn: () => endpoints.qualityAlerts(filters),
    refetchInterval: 30_000, // alerts refresh on their own
  });
}

export function useLedger(filters = {}) {
  return useQuery({
    queryKey: qk.ledger(filters),
    queryFn: () => endpoints.ledger(filters),
    refetchInterval: 15_000,
  });
}

export function useOverrideRate(agent, windowDays = 30) {
  return useQuery({
    queryKey: qk.overrideRate(agent, windowDays),
    queryFn: () => endpoints.overrideRate(agent, windowDays),
    enabled: !!agent,
  });
}

export function useMlStatus() {
  return useQuery({
    queryKey: qk.mlStatus,
    queryFn: () => endpoints.mlStatus(),
    staleTime: 30_000,
  });
}

export function useHealth() {
  return useQuery({
    queryKey: qk.health,
    queryFn: () => endpoints.health(),
    refetchInterval: 30_000,
  });
}

export function useLlmProviders() {
  return useQuery({
    queryKey: qk.llmProviders,
    queryFn: () => endpoints.llmProviders(),
    staleTime: 15_000,
  });
}

export function useSaveLlmProvider() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ providerId, ...body }) => endpoints.saveLlmProvider(providerId, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: qk.llmProviders });
    },
  });
}

export function useTestLlmProvider() {
  return useMutation({
    mutationFn: ({ providerId, ...body }) => endpoints.testLlmProvider(providerId, body),
  });
}

// ── Knowledge Graph (TASK 5) ────────────────────────────────────────

export function useKgStats() {
  return useQuery({
    queryKey: qk.kgStats,
    queryFn: () => endpoints.kgStats(),
    refetchInterval: 60_000,
  });
}

export function useKgRebuild() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (force = true) => endpoints.kgRebuild(force),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["kg"] });
    },
  });
}

export function useKgSameBatchFailure(batchId, opts = {}) {
  return useQuery({
    queryKey: qk.kgSameBatchFailure(batchId),
    queryFn: () => endpoints.kgSameBatchFailure(batchId, opts.limit ?? 10),
    enabled: !!batchId,
  });
}

export function useKgTechnicianEfficacy(opts = {}) {
  return useQuery({
    queryKey: qk.kgTechnicianEfficacy(opts.windowDays ?? 365),
    queryFn: () =>
      endpoints.kgTechnicianEfficacy(opts.windowDays ?? 365, opts.limit ?? 50),
  });
}

export function useKgSupplierQuality(supplierId, opts = {}) {
  return useQuery({
    queryKey: qk.kgSupplierQuality(supplierId),
    queryFn: () => endpoints.kgSupplierQuality(supplierId, opts.limit ?? 25),
    enabled: !!supplierId,
  });
}

export function useKgWarrantyFraudRings(opts = {}) {
  return useQuery({
    queryKey: qk.kgWarrantyFraudRings,
    queryFn: () => endpoints.kgWarrantyFraudRings(opts.limit ?? 25),
  });
}

export function useKgCrossCustomerPrediction(
  productSku,
  component,
  symptomId,
  opts = {},
) {
  return useQuery({
    queryKey: qk.kgCrossCustomerPrediction(productSku, component, symptomId),
    queryFn: () =>
      endpoints.kgCrossCustomerPrediction(
        productSku,
        component,
        symptomId,
        opts.limit ?? 10,
      ),
    enabled: !!productSku && !!component,
  });
}

// ── Writes (mutations) ─────────────────────────────────────────────

export function useAgentDecide(agentName) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (subject) => endpoints.agentDecide(agentName, subject),
    onSuccess: () => {
      // The decision just landed in the ledger. Invalidate every
      // view that depends on it.
      qc.invalidateQueries({ queryKey: ["ledger"] });
      qc.invalidateQueries({ queryKey: ["overrideRate"] });
      qc.invalidateQueries({ queryKey: qk.qualityAlerts({}) });
    },
  });
}

export function useAgentOverride(agentName) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ ledgerId, reason }) =>
      endpoints.agentOverride(agentName, ledgerId, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["ledger"] });
      qc.invalidateQueries({ queryKey: ["overrideRate"] });
    },
  });
}

// Generic ticket close (for the "Approve & Close" button on Triage).
// In v2.1 this would call POST /api/v1/tickets/{id}/close.
export function useCloseTicket() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ ticketId, ledgerId, outcome }) => {
      // For v2, we record the outcome against the ledger row.
      // The actual ticket close uses the warehouse directly.
      await api.post(
        `/api/v1/agents/support/override?ledger_id=${encodeURIComponent(ledgerId)}`,
        { reason: "ticket.closed" },
      );
      return { ticketId, ledgerId, outcome };
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["ledger"] });
    },
  });
}
