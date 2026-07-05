"""Quality surface — same-batch alerts (the demo-closer)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from src.api.schemas import QualityAlert, QualityAlertsResponse
from src.knowledge import list_quality_alerts
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/quality", tags=["quality"])

DEFAULT_SCAN_WINDOW_DAYS = 30
MIN_TICKETS = 5
MIN_SPIKE_RATIO = 2.0


@router.get(
    "/alerts",
    response_model=QualityAlertsResponse,
    dependencies=[Depends(require_api_key)],
)
def alerts(
    min_tickets: int = Query(MIN_TICKETS, ge=1),
    limit: int = Query(20, ge=1, le=100),
    window_days: int = Query(
        DEFAULT_SCAN_WINDOW_DAYS,
        ge=1,
        le=365,
        description="Days into the past counted as 'recent'.",
    ),
    baseline_days: int = Query(
        365,
        ge=30,
        le=730,
        description="Days into the past used as the baseline.",
    ),
    reference_date: str | None = Query(
        None,
        description="Anchor date (ISO); defaults to today. Useful for demos on older data.",
    ),
) -> QualityAlertsResponse:
    rows = list_quality_alerts(
        min_tickets=min_tickets,
        limit=limit,
        window_days=window_days,
        baseline_days=baseline_days,
        reference_date=reference_date,
    )
    # Normalize date fields returned by DuckDB.
    for r in rows:
        v = r.get("last_seen")
        if hasattr(v, "isoformat"):
            r["last_seen"] = v.isoformat()
    return QualityAlertsResponse(
        alerts=[QualityAlert(**r) for r in rows],
        scan_window_days=window_days,
        thresholds={"min_tickets": MIN_TICKETS, "min_spike_ratio": MIN_SPIKE_RATIO},
    )
