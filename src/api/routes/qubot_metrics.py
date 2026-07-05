"""GET /api/qubot/metrics — aggregated per-question counters (v3 §9.3, FR11)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from src.api.metrics import snapshot
from src.security import require_api_key

router = APIRouter(prefix="/api/qubot", tags=["qubot"])


@router.get("/metrics", dependencies=[Depends(require_api_key)])
def qubot_metrics() -> dict:
    return snapshot()