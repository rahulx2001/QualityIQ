"""Public API schemas.

PII-safe by default: customer_id, purchase_date, city, raw ticket
description are only returned on routes that explicitly opt in
(`/api/v1/tickets/{id}` and the agent-decide routes).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SeverityDistribution(BaseModel):
    low: int
    medium: int
    critical: int


class OverviewResponse(BaseModel):
    total_tickets: int
    critical_tickets: int
    anomaly_pattern_hits: int
    repeat_customers: int
    avg_days_to_resolve: float
    severity_distribution: SeverityDistribution


class AnomalyResponse(BaseModel):
    component: str
    product: str
    region: str
    ticket_count: int
    critical_rate: float
    severity_breakdown: dict[str, int]


class CopilotRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class CopilotResponse(BaseModel):
    answer: str
    grounded: bool = True
    context_used: list[str]


# ── Agent surfaces ──────────────────────────────────────────────────


class AgentTriageRequest(BaseModel):
    """Either `ticket_id` (look up the row) or `ticket` (inline)."""

    ticket_id: str | None = None
    ticket: dict[str, Any] | None = None


class AgentRCARequest(BaseModel):
    """Either `cluster` (product/component/region) or `ticket` (inline)."""

    cluster: dict[str, Any] | None = None
    ticket: dict[str, Any] | None = None
    ticket_id: str | None = None  # convenience: load from warehouse


class AgentQualityRequest(BaseModel):
    limit: int = 20
    window_days: int = 30
    baseline_days: int = 365
    reference_date: str | None = None


class AgentOverrideRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class AgentDecisionResponse(BaseModel):
    """What the dashboard renders after a decide() call."""

    ledger_id: str
    agent_name: str
    workflow: str
    tier_at_decision: str
    subject_type: str
    subject_id: str
    confidence: float | None
    rationale: str
    payload: dict[str, Any]
    citations: list[dict[str, Any]]


class AgentPersonnelFile(BaseModel):
    name: str
    mission: str
    scope: str
    current_tier: str
    review_kpis: list[str]
    promote_to: str | None = None


class AgentsListResponse(BaseModel):
    agents: list[AgentPersonnelFile]


# ── Cluster & quality surfaces ──────────────────────────────────────


class ClusterRow(BaseModel):
    product_sku: str
    product_name: str | None = None
    component: str
    region: str | None = None
    severity: str | None = None
    ticket_count: int
    customer_count: int | None = None
    last_seen: str | None = None
    first_seen: str | None = None


class ClustersResponse(BaseModel):
    clusters: list[ClusterRow]


class QualityAlert(BaseModel):
    product_sku: str
    product_name: str | None = None
    component: str
    region: str
    ticket_count: int
    monthly_baseline: float | None = None
    spike_ratio: float | None = None
    last_seen: str | None = None


class QualityAlertsResponse(BaseModel):
    alerts: list[QualityAlert]
    scan_window_days: int
    thresholds: dict[str, Any]


# ── Ledger surfaces ─────────────────────────────────────────────────


class LedgerRow(BaseModel):
    ledger_id: str
    agent_name: str
    workflow: str
    tier_at_decision: str
    subject_type: str
    subject_id: str
    decision: dict[str, Any] | None = None
    rationale: str | None = None
    citations: list[dict[str, Any]] | None = None
    confidence: float | None = None
    proposed_at: str
    decided_at: str | None = None
    decided_by: str | None = None
    override: bool = False
    override_reason: str | None = None
    outcome: dict[str, Any] | None = None


class LedgerResponse(BaseModel):
    rows: list[LedgerRow]


class OverrideRateResponse(BaseModel):
    agent_name: str
    window_days: int
    total_decisions: int
    overrides: int
    override_rate: float


# ── Knowledge Graph surfaces (TASK 5) ─────────────────────────────


class KGNodeCount(BaseModel):
    node_type: str
    count: int


class KGEdgeCount(BaseModel):
    edge_type: str
    count: int


class KGBuildInfo(BaseModel):
    build_id: str
    started_at: str | None = None
    finished_at: str | None = None
    status: str | None = None
    notes: str | None = None


class KGStatsResponse(BaseModel):
    node_counts: list[KGNodeCount]
    edge_counts: list[KGEdgeCount]
    last_build: KGBuildInfo | None = None


class KGRebuildResponse(BaseModel):
    build_id: str
    tickets: int
    nodes: int
    edges: int
    elapsed_seconds: float
    source: str | None = None


class KGBatchFailureRow(BaseModel):
    failure_mode_id: str
    failure_mode: str
    batch_ticket_count: int
    global_ticket_count: int
    batch_share: float | None = None


class KGTechnicianRow(BaseModel):
    technician_id: str
    name: str | None = None
    facility_id: str | None = None
    cert_level: str | None = None
    tenure_months: int | None = None
    repair_count: int
    critical_repairs: int
    parts_used: int
    critical_share: float


class KGSupplierFailureRow(BaseModel):
    failure_mode_id: str
    failure_mode: str
    supplier_ticket_count: int
    global_ticket_count: int
    supplier_share: float | None = None


class KGWarrantyFraudRow(BaseModel):
    customer_id: str
    customer_name: str | None = None
    claim_count: int
    distinct_root_causes: int
    model_count: int
    no_fault_count: int
    no_fault_share: float
    suspicion_score: float


class KGCrossCustomerRow(BaseModel):
    failure_mode_id: str
    failure_mode: str
    failure_ticket_count: int
    root_cause_id: str | None = None
    root_cause: str | None = None
    cause_ticket_count: int
