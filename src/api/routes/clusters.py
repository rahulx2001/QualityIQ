"""Cluster browser — the same (product, component) grouping that
DBSCAN would produce on `description_vector` later. Deterministic, no ML.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from src.api.schemas import ClusterRow, ClustersResponse
from src.knowledge import list_clusters
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/clusters", tags=["clusters"])


@router.get(
    "", response_model=ClustersResponse, dependencies=[Depends(require_api_key)]
)
def browse_clusters(
    product_sku: str | None = Query(None, description="Filter by product SKU"),
    region: str | None = Query(None, description="Filter by region"),
    severity: str | None = Query(None, description="Filter by severity"),
    since: str | None = Query(None, description="ISO date; only tickets on/after this"),
    limit: int = Query(50, ge=1, le=500),
) -> ClustersResponse:
    rows = list_clusters(
        product_sku=product_sku,
        region=region,
        severity=severity,
        since=since,
        limit=limit,
    )
    # DuckDB returns date objects; normalize to ISO strings for JSON.
    for r in rows:
        for k in ("last_seen", "first_seen"):
            v = r.get(k)
            if hasattr(v, "isoformat"):
                r[k] = v.isoformat()
    return ClustersResponse(
        clusters=[
            ClusterRow(**{k: v for k, v in r.items() if k in ClusterRow.model_fields})
            for r in rows
        ]
    )
