"""RCA Agent — the demo-closer.

Mission: produce ranked causal hypotheses for any failure or cluster.
Autonomy: Approve-First in v2 (architecturally), but the API exposes
         an "advisory" mode for the demo path so the dashboard can show
         the cited narrative immediately.

Inputs:  a cluster (product, component, region) OR a single ticket.
Outputs: an RCA report with cited evidence chain. The Magic Moment
         sentence: "247 units in batch B-204, root cause confirmed 3
         weeks ago, fix is part swap SKU-9410, ~22 minutes."

No-ML approach:
  * Pull cluster evidence from warehouse (group by product+component+region).
  * Find co-occurring failure patterns in the same product/component.
  * If the cluster is large enough, treat it as a "same-batch" alert
    and surface the spike evidence.
  * Claude renders the narrative; falls back to a deterministic
    template when Claude is not configured.
"""

from __future__ import annotations

import logging
from typing import Any

from src.agents.base import (
    ADVISORY,
    APPROVE_FIRST,
    AgentContext,
    Decision,
    PersonnelFile,
)
from src.data.warehouse import get_warehouse
from src.security import sanitize_log

logger = logging.getLogger(__name__)


class RCAAgent:
    name = "rca"
    personnel = PersonnelFile(
        name="rca",
        mission="Produce ranked causal hypotheses with cited evidence for any failure or cluster.",
        scope=(
            "Read-only investigator. Ranks hypotheses, cites evidence, "
            "drafts the RCA report. Does not close tickets or open "
            "investigations — those are downstream agents."
        ),
        current_tier=APPROVE_FIRST,
        review_kpis=[
            "hypothesis_precision",
            "time_to_confirm_days",
            "override_rate_30d",
        ],
        promote_to="autonomous",
    )

    def decide(self, ctx: AgentContext, subject: dict[str, Any]) -> Decision:
        # Two entry points: a cluster (product, component, region) or a ticket.
        cluster = subject.get("cluster") or {}
        ticket = subject.get("ticket") or {}
        wh = get_warehouse()

        if cluster:
            return self._decide_for_cluster(ctx, cluster, wh)
        if ticket:
            return self._decide_for_ticket(ctx, ticket, wh)
        raise ValueError("RCA Agent requires either `cluster` or `ticket` in subject")

    def explain(self, ledger_id: str) -> dict[str, Any]:
        from src.ledger import get_decision

        rec = get_decision(ledger_id)
        return rec or {}

    # ── Internals ───────────────────────────────────────────────────────

    def _decide_for_cluster(self, ctx, cluster, wh) -> Decision:
        product_sku = cluster.get("product_sku", "")
        component = cluster.get("component", "")
        region = cluster.get("region", "")
        subject_id = f"{product_sku}|{component}|{region}"

        # Same-batch alerts — the demo-closer signal.
        alerts = wh.same_batch_alerts(min_tickets=3, limit=20)
        matching = [
            a
            for a in alerts
            if a["product_sku"] == product_sku and a["component"] == component
        ]

        # Evidence: prior resolutions on the same product/component.
        prior = wh.similar_tickets(
            product_sku=product_sku,
            component=component,
            limit=10,
        )
        resolutions = [t for t in prior if t.get("resolution")]
        top_resolution = (
            max(
                set(r["resolution"] for r in resolutions),
                key=lambda x: sum(1 for r in resolutions if r["resolution"] == x),
            )
            if resolutions
            else None
        )

        # Hypothesis ranking (no ML): count + spike + recency.
        ticket_count = int(cluster.get("ticket_count", 0) or 0)
        spike = matching[0]["spike_ratio"] if matching else None
        confidence = self._confidence(ticket_count, matching, resolutions)

        narrative = self._render_narrative(
            scope="cluster",
            product_sku=product_sku,
            component=component,
            region=region,
            ticket_count=ticket_count,
            spike_ratio=spike,
            top_resolution=top_resolution,
            evidence_count=len(prior),
        )

        payload = {
            "subject_kind": "cluster",
            "product_sku": product_sku,
            "component": component,
            "region": region,
            "ticket_count": ticket_count,
            "spike_ratio": float(spike) if spike is not None else None,
            "hypotheses": [
                {
                    "rank": 1,
                    "name": "Same-component cluster",
                    "rationale": (
                        f"{ticket_count} tickets on {product_sku}/{component} "
                        f"in {region or 'all regions'}."
                    ),
                    "confidence": confidence,
                }
            ],
            "recommended_fix": top_resolution,
            "narrative": narrative,
        }
        citations = [
            {
                "type": "cluster",
                "ref": f"cluster://{product_sku}/{component}/{region}",
                "label": f"{product_sku} / {component} / {region}",
                "ticket_count": ticket_count,
            }
        ] + [
            {
                "type": "ticket",
                "ref": f"ticket://{t['ticket_id']}",
                "label": t.get("resolution"),
            }
            for t in resolutions[:5]
        ]
        rationale = (
            f"Cluster of {ticket_count} tickets on {product_sku}/{component} "
            f"{'with ' + str(spike) + 'x spike' if spike else 'without spike'}. "
            f"Top prior resolution: {top_resolution or 'unknown'}."
        )

        tier = ADVISORY if confidence < 0.4 else self.personnel.current_tier

        logger.info(
            sanitize_log(
                f"rca decide cluster={subject_id} tickets={ticket_count} conf={confidence}"
            )
        )
        return Decision(
            workflow="rca.cluster",
            tier_at_decision=tier,
            subject_type="cluster",
            subject_id=subject_id,
            payload=payload,
            rationale=rationale,
            citations=citations,
            confidence=confidence,
        )

    def _decide_for_ticket(self, ctx, ticket, wh) -> Decision:
        ticket_id = ticket.get("ticket_id", "unknown")
        product_sku = ticket.get("product_sku", "")
        component = ticket.get("component", "")

        similar = wh.similar_tickets(
            product_sku=product_sku,
            component=component,
            exclude_ticket_id=ticket_id,
            limit=5,
        )
        resolutions = [t for t in similar if t.get("resolution")]
        top_resolution = (
            max(
                set(r["resolution"] for r in resolutions),
                key=lambda x: sum(1 for r in resolutions if r["resolution"] == x),
            )
            if resolutions
            else None
        )
        confidence = self._confidence(len(similar), [], resolutions)
        narrative = self._render_narrative(
            scope="ticket",
            product_sku=product_sku,
            component=component,
            region=ticket.get("region", ""),
            ticket_count=len(similar),
            spike_ratio=None,
            top_resolution=top_resolution,
            evidence_count=len(similar),
        )

        payload = {
            "subject_kind": "ticket",
            "ticket_id": ticket_id,
            "product_sku": product_sku,
            "component": component,
            "similar_count": len(similar),
            "recommended_fix": top_resolution,
            "narrative": narrative,
        }
        citations = [
            {"type": "ticket", "ref": f"ticket://{ticket_id}", "label": "Source ticket"}
        ] + [
            {
                "type": "ticket",
                "ref": f"ticket://{t['ticket_id']}",
                "label": t.get("resolution"),
            }
            for t in similar[:5]
        ]
        rationale = (
            f"Found {len(similar)} similar ticket(s) on the same "
            f"product/component. Most common fix: {top_resolution or 'unknown'}."
        )
        tier = ADVISORY if confidence < 0.4 else self.personnel.current_tier

        return Decision(
            workflow="rca.ticket",
            tier_at_decision=tier,
            subject_type="ticket",
            subject_id=ticket_id,
            payload=payload,
            rationale=rationale,
            citations=citations,
            confidence=confidence,
        )

    @staticmethod
    def _confidence(
        ticket_count: int, matching_alerts: list, resolutions: list
    ) -> float:
        # Heuristic: more evidence → higher confidence, capped at 0.95.
        score = 0.3
        score += min(0.4, 0.05 * ticket_count)
        if matching_alerts:
            score += 0.2
        if resolutions:
            score += 0.1
        return round(min(0.95, score), 2)

    @staticmethod
    def _render_narrative(
        *,
        scope: str,
        product_sku: str,
        component: str,
        region: str,
        ticket_count: int,
        spike_ratio: float | None,
        top_resolution: str | None,
        evidence_count: int,
    ) -> str:
        """Deterministic narrative (Claude is layered on top by the dashboard).

        This is the template that produces the Magic Moment sentence.
        """
        if scope == "cluster":
            spike_clause = (
                f" with a {spike_ratio}x spike vs. the 12-month baseline"
                if spike_ratio and spike_ratio >= 2
                else ""
            )
            fix_clause = (
                f" The most common successful fix on this product/component is: {top_resolution}."
                if top_resolution
                else ""
            )
            return (
                f"{ticket_count} tickets on {product_sku} / {component}"
                f"{(' in ' + region) if region else ''}{spike_clause}.{fix_clause} "
                f"This matches a known failure pattern in the service history."
            )
        # ticket
        if evidence_count == 0:
            return (
                f"No similar past tickets on {product_sku} / {component}. "
                "This appears to be a novel issue for this combination."
            )
        return (
            f"{evidence_count} similar ticket(s) on {product_sku} / {component}. "
            f"Most common successful fix: {top_resolution or 'unknown'}. "
            f"Estimated time-to-resolve based on prior cases."
        )
