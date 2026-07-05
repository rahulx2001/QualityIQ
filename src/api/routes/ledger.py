"""Ledger read surface — override rate, decision log, promotion candidates."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from src.api.schemas import (
    LedgerResponse,
    LedgerRow,
    OverrideRateResponse,
)
from src.ledger import list_decisions, override_rate, promotion_candidates
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/ledger", tags=["ledger"])


@router.get("", response_model=LedgerResponse, dependencies=[Depends(require_api_key)])
def list_rows(
    agent_name: str | None = Query(None),
    workflow: str | None = Query(None),
    subject_type: str | None = Query(None),
    subject_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
) -> LedgerResponse:
    rows = list_decisions(
        agent_name=agent_name,
        workflow=workflow,
        subject_type=subject_type,
        subject_id=subject_id,
        limit=limit,
    )
    # Normalize datetimes to ISO strings.
    for r in rows:
        for k in ("proposed_at", "decided_at"):
            v = r.get(k)
            if hasattr(v, "isoformat"):
                r[k] = v.isoformat()
    return LedgerResponse(
        rows=[
            LedgerRow(**{k: v for k, v in r.items() if k in LedgerRow.model_fields})
            for r in rows
        ]
    )


@router.get(
    "/override-rate/{agent_name}",
    response_model=OverrideRateResponse,
    dependencies=[Depends(require_api_key)],
)
def get_override_rate(
    agent_name: str,
    window_days: int = Query(30, ge=1, le=365),
) -> OverrideRateResponse:
    rec = override_rate(agent_name=agent_name, window_days=window_days)
    return OverrideRateResponse(**rec)


@router.get(
    "/promotion-candidates",
    dependencies=[Depends(require_api_key)],
)
def get_promotion_candidates() -> dict:
    return {"candidates": promotion_candidates()}
