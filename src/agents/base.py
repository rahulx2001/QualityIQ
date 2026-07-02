"""Agent SDK — the contract every agent implements.

This is the architecture's Appendix C. Every concrete agent
(support, rca, quality, warranty, technician_copilot, inventory,
scheduler, executive) implements `Agent`. Every decision flows
through `decide_and_emit`, which:

  1. Calls `agent.decide(ctx, subject)`
  2. Writes the result to the Action Ledger (the spine)
  3. Returns the ledger_id for the API/dashboard to track

Agents are first-class employees with a personnel file. They have a
name, a mission, a scope, and a current autonomy tier.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from src.ledger import DecisionPayload, append, record_outcome

logger = logging.getLogger(__name__)


# ── Tier definitions (architecture Appendix E) ─────────────────────────

ADVISORY = "advisory"
APPROVE_FIRST = "approve_first"
AUTONOMOUS = "autonomous"
TIERS = (ADVISORY, APPROVE_FIRST, AUTONOMOUS)


# ── Personnel file (architecture § 4) ─────────────────────────────────


@dataclass(frozen=True)
class PersonnelFile:
    """The 'résumé' of an agent. One row in the `agents` table in v2."""

    name: str
    mission: str
    scope: str
    current_tier: str
    review_kpis: list[str] = field(default_factory=list)
    promote_to: str | None = None  # the next tier, if any


# ── Context and Decision ──────────────────────────────────────────────


@dataclass(frozen=True)
class AgentContext:
    """Per-call context. In v1.1 this carries the tenant_id."""

    actor: str = "system"  # 'system' | 'user:<id>' | 'agent:<name>'
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass(frozen=True)
class Decision:
    """The structured output of an agent decision.

    A `Decision` is what an agent proposes. It is logged to the Action
    Ledger **before** any side effect (so the ledger is the source of
    truth even when the side effect fails).
    """

    workflow: str
    tier_at_decision: str  # 'advisory' | 'approve_first' | 'autonomous'
    subject_type: str
    subject_id: str
    payload: dict[str, Any]
    rationale: str
    citations: list[dict[str, Any]]
    confidence: float | None = None
    side_effects: list[dict[str, Any]] = field(default_factory=list)


# ── The Agent Protocol ────────────────────────────────────────────────


@runtime_checkable
class Agent(Protocol):
    name: str
    personnel: PersonnelFile

    def decide(self, ctx: AgentContext, subject: dict[str, Any]) -> Decision: ...

    def explain(self, ledger_id: str) -> dict[str, Any]:
        """Click-to-verify evidence for a logged decision."""
        ...


# ── The pipeline: decide → log → (optional) side-effect → outcome ────


def decide_and_emit(
    agent: Agent,
    ctx: AgentContext,
    subject: dict[str, Any],
    *,
    decided_by: str | None = None,
) -> tuple[str, Decision]:
    """Run the agent, log the decision, and return (ledger_id, decision).

    The side effects declared in `decision.side_effects` are NOT run
    here — they must be invoked explicitly by the caller after the
    human has had a chance to override (when the tier is approve_first).
    """
    decision = agent.decide(ctx, subject)
    ledger_id = append(
        DecisionPayload(
            agent_name=agent.name,
            workflow=decision.workflow,
            tier_at_decision=decision.tier_at_decision,
            subject_type=decision.subject_type,
            subject_id=decision.subject_id,
            decision=decision.payload,
            rationale=decision.rationale,
            citations=decision.citations,
            confidence=decision.confidence,
        ),
        decided_by=decided_by,
    )
    logger.info(
        "agent=%s workflow=%s tier=%s subject=%s:%s ledger_id=%s",
        agent.name,
        decision.workflow,
        decision.tier_at_decision,
        decision.subject_type,
        decision.subject_id,
        ledger_id,
    )
    return ledger_id, decision


def record_outcome_for(ledger_id: str, outcome: dict[str, Any]) -> None:
    """Close the loop: record the actual outcome of a side effect."""
    record_outcome(ledger_id, outcome)
