"""Knowledge layer — convenient read-side helpers for the agents and
dashboard, plus the Knowledge Graph (TASK 5) surface.

Two things in this package:

  1. Thin read-side wrappers over the warehouse (`get_ticket_or_404`,
     `list_clusters`, `list_quality_alerts`) — these existed first and
     the agents depend on them.

  2. The Knowledge Graph (DuckDB-backed, kg_nodes/kg_edges) — added in
     TASK 5. See `src.knowledge.graph`, `src.knowledge.extractors`,
     `src.knowledge.queries`, and `src.knowledge.ontology`.

The KG must be built before any query function will return data. Call
`src.knowledge.extractors.build(force=True)` (or POST /api/v1/kg/rebuild
on the API) to populate it from the ticket CSV and synthetic dimension
data.
"""

from __future__ import annotations

from typing import Any

from src.data.warehouse import get_warehouse

# ── Pre-existing read helpers (kept for backward compatibility) ──────


def get_ticket_or_404(ticket_id: str) -> dict[str, Any]:
    t = get_warehouse().ticket(ticket_id)
    if not t:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"ticket {ticket_id} not found")
    return t


def list_clusters(
    *,
    product_sku: str | None = None,
    region: str | None = None,
    severity: str | None = None,
    since: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    return get_warehouse().cluster_browser(
        product_sku=product_sku,
        region=region,
        severity=severity,
        since=since,
        limit=limit,
    )


def list_quality_alerts(
    min_tickets: int = 5,
    limit: int = 20,
    window_days: int = 30,
    baseline_days: int = 365,
    reference_date: str | None = None,
) -> list[dict[str, Any]]:
    return get_warehouse().same_batch_alerts(
        min_tickets=min_tickets,
        limit=limit,
        window_days=window_days,
        baseline_days=baseline_days,
        reference_date=reference_date,
    )


# ── Knowledge Graph (TASK 5) ──────────────────────────────────────────
#
# Re-exported here so callers can do `from src.knowledge import kg_stats`
# without reaching into the submodules.


from src.knowledge.graph import (  # noqa: E402
    connection as _kg_connection,
)
from src.knowledge.graph import (
    drop_all as _kg_drop_all,
)
from src.knowledge.graph import (
    finish_build as _kg_finish_build,
)
from src.knowledge.graph import (
    is_built as _kg_is_built,
)
from src.knowledge.graph import (
    start_build as _kg_start_build,
)
from src.knowledge.graph import (
    stats as _kg_stats,
)
from src.knowledge.ontology import EdgeType, NodeType  # noqa: E402


def kg_stats() -> dict[str, Any]:
    """Node / edge counts + last-build metadata."""
    return _kg_stats()


def kg_is_built() -> bool:
    return _kg_is_built()


def kg_rebuild(*, force: bool = True, source: str = "api") -> dict[str, Any]:
    """Build (or rebuild) the knowledge graph. Returns a summary dict."""
    from src.knowledge.extractors import build as _build

    return _build(force=force, source=source)


def kg_same_batch_failure(batch_id: str, *, limit: int = 10) -> list[dict[str, Any]]:
    from src.knowledge.queries import same_batch_same_failure

    return same_batch_same_failure(batch_id, limit=limit)


def kg_technician_efficacy(
    *, window_days: int = 365, limit: int = 50
) -> list[dict[str, Any]]:
    from src.knowledge.queries import technician_efficacy

    return technician_efficacy(window_days=window_days, limit=limit)


def kg_supplier_quality(supplier_id: str, *, limit: int = 25) -> list[dict[str, Any]]:
    from src.knowledge.queries import supplier_quality

    return supplier_quality(supplier_id, limit=limit)


def kg_warranty_fraud_rings(*, limit: int = 25) -> list[dict[str, Any]]:
    from src.knowledge.queries import warranty_fraud_rings

    return warranty_fraud_rings(limit=limit)


def kg_cross_customer_prediction(
    product_sku: str,
    component: str,
    *,
    symptom_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    from src.knowledge.queries import cross_customer_prediction

    return cross_customer_prediction(
        product_sku, component, symptom_id=symptom_id, limit=limit
    )


__all__ = [
    "get_ticket_or_404",
    "list_clusters",
    "list_quality_alerts",
    "kg_stats",
    "kg_is_built",
    "kg_rebuild",
    "kg_same_batch_failure",
    "kg_technician_efficacy",
    "kg_supplier_quality",
    "kg_warranty_fraud_rings",
    "kg_cross_customer_prediction",
    "NodeType",
    "EdgeType",
]
