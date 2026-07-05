"""Rule-based cluster grouper (v2 default).

`// ML-DEFERRABLE`: replaced by `dbscan.py` once `models/cluster_dbscan.joblib`
exists on disk. The assignment shape (ClusterAssignment) is identical.
"""

from __future__ import annotations

from typing import Any

from src.ml_runtime.interfaces import ClusterAssignment, ClusterGrouper


class RuleBasedClusterGrouper:
    """Group by (product, component, region) — the v2 fallback.

    This produces the same coarse-grained grouping that the warehouse
    already uses for the cluster browser. When DBSCAN ships, it will
    produce finer semantic clusters (e.g. "drum_bearing_friction")
    that cut across (product, component) when the language is similar.
    """

    name = "cluster.rules.v1"

    def assign(
        self, ticket_text: str, ticket_meta: dict[str, Any]
    ) -> ClusterAssignment:
        product = ticket_meta.get("product_sku", "unknown")
        component = ticket_meta.get("component", "unknown")
        region = ticket_meta.get("region", "unknown")
        cluster_id = hash((product, component, region)) & 0x7FFFFFFF
        label = f"{product}|{component}|{region}"
        return ClusterAssignment(cluster_id=cluster_id, label=label, confidence=1.0)
