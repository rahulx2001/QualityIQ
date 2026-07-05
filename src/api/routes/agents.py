"""Agent-facing API routes.

The three priorities from the architecture:
    1. Support  (POST /api/v1/agents/support/decide)
    2. RCA      (POST /api/v1/agents/rca/decide)
    3. Quality  (POST /api/v1/agents/quality/decide)
Plus the override endpoint (POST /api/v1/agents/{name}/override) and
the personnel-file list (GET /api/v1/agents).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from src.agents import (
    ADVISORY,
    REGISTRY,
    AgentContext,
    decide_and_emit,
    quality_agent,
    rca_agent,
    support_agent,
)
from src.api.schemas import (
    AgentDecisionResponse,
    AgentOverrideRequest,
    AgentPersonnelFile,
    AgentQualityRequest,
    AgentRCARequest,
    AgentsListResponse,
    AgentTriageRequest,
)
from src.knowledge import get_ticket_or_404
from src.ledger import record_override
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@router.get(
    "", response_model=AgentsListResponse, dependencies=[Depends(require_api_key)]
)
def list_agents(request: Request) -> AgentsListResponse:
    """Personnel files of every registered agent."""
    items = [
        AgentPersonnelFile(
            name=p.name,
            mission=p.mission,
            scope=p.scope,
            current_tier=p.current_tier,
            review_kpis=list(p.review_kpis),
            promote_to=p.promote_to,
        )
        for p in REGISTRY.values()
    ]
    return AgentsListResponse(agents=items)


def _to_response(ledger_id: str, agent_name: str, decision) -> AgentDecisionResponse:
    return AgentDecisionResponse(
        ledger_id=ledger_id,
        agent_name=agent_name,
        workflow=decision.workflow,
        tier_at_decision=decision.tier_at_decision,
        subject_type=decision.subject_type,
        subject_id=decision.subject_id,
        confidence=decision.confidence,
        rationale=decision.rationale,
        payload=decision.payload,
        citations=decision.citations,
    )


@router.post(
    "/support/decide",
    response_model=AgentDecisionResponse,
    dependencies=[Depends(require_api_key)],
)
def support_decide(request: Request, body: AgentTriageRequest) -> AgentDecisionResponse:
    agent = support_agent()
    ticket = body.ticket
    if ticket is None and body.ticket_id:
        ticket = get_ticket_or_404(body.ticket_id)
    if not ticket:
        raise HTTPException(status_code=422, detail="Provide `ticket_id` or `ticket`")

    ledger_id, decision = decide_and_emit(
        agent, AgentContext(actor="user:api"), {"ticket": ticket}
    )
    return _to_response(ledger_id, agent.name, decision)


@router.post(
    "/rca/decide",
    response_model=AgentDecisionResponse,
    dependencies=[Depends(require_api_key)],
)
def rca_decide(request: Request, body: AgentRCARequest) -> AgentDecisionResponse:
    agent = rca_agent()
    cluster = body.cluster
    ticket = body.ticket
    if ticket is None and body.ticket_id:
        ticket = get_ticket_or_404(body.ticket_id)
    if not cluster and not ticket:
        raise HTTPException(
            status_code=422, detail="Provide `cluster`, `ticket`, or `ticket_id`"
        )
    ledger_id, decision = decide_and_emit(
        agent,
        AgentContext(actor="user:api"),
        {"cluster": cluster, "ticket": ticket},
    )
    return _to_response(ledger_id, agent.name, decision)


@router.post(
    "/quality/decide",
    response_model=AgentDecisionResponse,
    dependencies=[Depends(require_api_key)],
)
def quality_decide(
    request: Request, body: AgentQualityRequest
) -> AgentDecisionResponse:
    agent = quality_agent()
    ledger_id, decision = decide_and_emit(
        agent,
        AgentContext(actor="user:api"),
        {
            "limit": body.limit,
            "window_days": body.window_days,
            "baseline_days": body.baseline_days,
            "reference_date": body.reference_date,
        },
    )
    return _to_response(ledger_id, agent.name, decision)


@router.post(
    "/{name}/override",
    dependencies=[Depends(require_api_key)],
)
def override_decision(name: str, ledger_id: str, body: AgentOverrideRequest) -> dict:
    """Record a human override against a previously logged decision."""
    if name not in REGISTRY:
        raise HTTPException(status_code=404, detail=f"agent '{name}' not found")
    try:
        record_override(ledger_id, reason=body.reason, by="user:api")
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"ok": True, "ledger_id": ledger_id, "override_reason": body.reason}
