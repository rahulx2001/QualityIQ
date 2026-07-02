"""Knowledge Graph API (TASK 5).

Exposes the 5 product use cases + a stats endpoint and a rebuild
trigger. The graph is rebuilt synchronously on POST /rebuild; on a
10k-ticket dataset this takes ~30s. For a production deployment you
would move this to a background task and stream progress.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.schemas import (
    KGBatchFailureRow,
    KGCrossCustomerRow,
    KGEdgeCount,
    KGNodeCount,
    KGRebuildResponse,
    KGStatsResponse,
    KGSupplierFailureRow,
    KGTechnicianRow,
    KGWarrantyFraudRow,
)
from src.knowledge import (
    kg_cross_customer_prediction,
    kg_is_built,
    kg_rebuild,
    kg_same_batch_failure,
    kg_stats,
    kg_supplier_quality,
    kg_technician_efficacy,
    kg_warranty_fraud_rings,
)
from src.security import require_api_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/kg", tags=["knowledge-graph"])


def _ensure_built() -> None:
    if not kg_is_built():
        raise HTTPException(
            status_code=409,
            detail=(
                "Knowledge graph is not built yet. POST /api/v1/kg/rebuild "
                "to build it from the current ticket data."
            ),
        )


# ── stats / meta ─────────────────────────────────────────────────────


@router.get(
    "/stats",
    response_model=KGStatsResponse,
    dependencies=[Depends(require_api_key)],
)
def stats() -> KGStatsResponse:
    s = kg_stats()
    last = s.get("last_build")
    return KGStatsResponse(
        node_counts=[KGNodeCount(**x) for x in s["node_counts"]],
        edge_counts=[KGEdgeCount(**x) for x in s["edge_counts"]],
        last_build=last,
    )


# ── rebuild (synchronous, ~30s on 10k tickets) ───────────────────────


@router.post(
    "/rebuild",
    response_model=KGRebuildResponse,
    dependencies=[Depends(require_api_key)],
)
def rebuild(force: bool = Query(True), source: str = Query("api")) -> KGRebuildResponse:
    logger.info("kg rebuild requested force=%s source=%s", force, source)
    summary = kg_rebuild(force=force, source=source)
    return KGRebuildResponse(
        build_id=summary["build_id"],
        tickets=summary["tickets"],
        nodes=summary["nodes"],
        edges=summary["edges"],
        elapsed_seconds=summary["elapsed_seconds"],
        source=source,
    )


# ── 1. Same batch, same failure inference ────────────────────────────


@router.get(
    "/same-batch-failure",
    response_model=list[KGBatchFailureRow],
    dependencies=[Depends(require_api_key)],
)
def same_batch_failure(
    batch_id: str = Query(
        ..., description="Canonical batch id, e.g. BATCH-WM-X200-202401"
    ),
    limit: int = Query(10, ge=1, le=100),
) -> list[KGBatchFailureRow]:
    _ensure_built()
    rows = kg_same_batch_failure(batch_id, limit=limit)
    return [KGBatchFailureRow(**r) for r in rows]


# ── 2. Technician efficacy ──────────────────────────────────────────


@router.get(
    "/technician-efficacy",
    response_model=list[KGTechnicianRow],
    dependencies=[Depends(require_api_key)],
)
def technician_efficacy(
    window_days: int = Query(365, ge=1, le=3650),
    limit: int = Query(50, ge=1, le=200),
) -> list[KGTechnicianRow]:
    _ensure_built()
    rows = kg_technician_efficacy(window_days=window_days, limit=limit)
    return [KGTechnicianRow(**r) for r in rows]


# ── 3. Supplier quality ─────────────────────────────────────────────


@router.get(
    "/supplier-quality",
    response_model=list[KGSupplierFailureRow],
    dependencies=[Depends(require_api_key)],
)
def supplier_quality(
    supplier_id: str = Query(..., description="Supplier canonical id, e.g. SUP-WM-01"),
    limit: int = Query(25, ge=1, le=100),
) -> list[KGSupplierFailureRow]:
    _ensure_built()
    rows = kg_supplier_quality(supplier_id, limit=limit)
    return [KGSupplierFailureRow(**r) for r in rows]


# ── 4. Warranty fraud rings ─────────────────────────────────────────


@router.get(
    "/warranty-fraud-rings",
    response_model=list[KGWarrantyFraudRow],
    dependencies=[Depends(require_api_key)],
)
def warranty_fraud_rings(
    limit: int = Query(25, ge=1, le=200),
) -> list[KGWarrantyFraudRow]:
    _ensure_built()
    rows = kg_warranty_fraud_rings(limit=limit)
    return [KGWarrantyFraudRow(**r) for r in rows]


# ── 5. Cross-customer failure prediction ────────────────────────────


@router.get(
    "/cross-customer-prediction",
    response_model=list[KGCrossCustomerRow],
    dependencies=[Depends(require_api_key)],
)
def cross_customer_prediction(
    product_sku: str = Query(..., description="Model SKU, e.g. WM-X200"),
    component: str = Query(..., description="Component name, e.g. Motor"),
    symptom_id: str | None = Query(
        None, description="Optional symptom id, e.g. SYM-NOISE"
    ),
    limit: int = Query(10, ge=1, le=50),
) -> list[KGCrossCustomerRow]:
    _ensure_built()
    rows = kg_cross_customer_prediction(
        product_sku, component, symptom_id=symptom_id, limit=limit
    )
    return [KGCrossCustomerRow(**r) for r in rows]
