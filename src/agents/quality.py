"""Quality Agent — the same-batch alerter.

Mission: detect emerging defect patterns within days, not weeks.
Autonomy: Autonomous (for detection); Approve-First (for opening
         cross-supplier investigations — not implemented in v2).

Inputs : the full ticket stream (read via warehouse).
Outputs: cluster alerts with cited evidence. One Decision per alert.

No-ML approach (the architecture's `// ML-DEFERRABLE` seam):
  * Group tickets by (product, component, region) over a 30-day window.
  * Compare against the prior 12-month baseline.
  * Fire an alert when ticket_count >= N AND the count is meaningfully
    higher than the baseline.
  * v2.1 swaps the count rule for an Isolation-Forest on daily counts.
"""

from __future__ import annotations

import logging
from typing import Any

from src.agents.base import (
    ADVISORY,
    AUTONOMOUS,
    AgentContext,
    Decision,
    PersonnelFile,
)
from src.data.warehouse import get_warehouse
from src.ml_runtime import get_anomaly_detector
from src.security import sanitize_log

logger = logging.getLogger(__name__)


class QualityAgent:
    name = "quality"
    personnel = PersonnelFile(
        name="quality",
        mission="Detect emerging defect patterns within days, not weeks.",
        scope=(
            "Watch the ticket stream. Fire cluster alerts when a "
            "(product, component, region) combination is spiking. "
            "Auto-open investigation cases when cluster velocity "
            "exceeds the threshold. (Investigation auto-open ships in v2.1.)"
        ),
        current_tier=AUTONOMOUS,
        review_kpis=[
            "cluster_detection_lead_days",
            "false_alert_dismissal_rate",
            "supplier_scorecard_freshness_days",
        ],
        promote_to=None,
    )

    # Default rule thresholds (the architecture's G.1 spirit).
    MIN_TICKETS = 5
    MIN_SPIKE_RATIO = 2.0  # 2x the monthly baseline

    def decide(self, ctx: AgentContext, subject: dict[str, Any]) -> Decision:
        """Run the full scan. One Decision per alert (so each is auditable)."""
        wh = get_warehouse()
        window_days = int(subject.get("window_days", 30))
        baseline_days = int(subject.get("baseline_days", 365))
        reference_date = subject.get("reference_date")
        alerts = wh.same_batch_alerts(
            min_tickets=self.MIN_TICKETS,
            limit=subject.get("limit", 20),
            window_days=window_days,
            baseline_days=baseline_days,
            reference_date=reference_date,
        )
        detector = get_anomaly_detector()
        firing: list[dict[str, Any]] = []
        for a in alerts:
            baseline = float(a.get("monthly_baseline") or 0)
            res = detector.score(
                recent_count=int(a["ticket_count"]),
                baseline_count=baseline,
                window_days=window_days,
            )
            entry = dict(a)
            entry["ml_reason"] = res.reason
            entry["ml_score"] = res.score
            if res.is_anomaly:
                firing.append(entry)

        # Confidence: a function of how strong the spike is and how many
        # tickets we have to back it up.
        confidence = self._confidence(firing)

        payload = {
            "scan_window_days": window_days,
            "baseline_days": baseline_days,
            "alerts_considered": len(alerts),
            "alerts_firing": len(firing),
            "alerts": firing,
            "thresholds": {
                "min_tickets": self.MIN_TICKETS,
                "min_spike_ratio": self.MIN_SPIKE_RATIO,
            },
        }
        citations = [
            {
                "type": "alert",
                "ref": f"alert://{a['product_sku']}/{a['component']}/{a['region']}",
                "label": (
                    f"{a.get('product_name', a['product_sku'])} / "
                    f"{a['component']} / {a['region']}"
                ),
                "ticket_count": int(a["ticket_count"]),
                "spike_ratio": float(a["spike_ratio"])
                if a.get("spike_ratio")
                else None,
            }
            for a in firing[:10]
        ]
        rationale = (
            f"Scanned the last {window_days} day(s) against a {baseline_days}-day "
            f"baseline using {detector.name}. {len(alerts)} (product, component, region) "
            f"groups crossed the {self.MIN_TICKETS}-ticket threshold; "
            f"{len(firing)} of those were flagged as anomalies. "
            f"The top ones are surfaced in `alerts`."
        )

        tier = ADVISORY if confidence < 0.4 else self.personnel.current_tier

        logger.info(
            sanitize_log(
                f"quality scan firing={len(firing)} considered={len(alerts)} conf={confidence}"
            )
        )
        return Decision(
            workflow="quality.scan",
            tier_at_decision=tier,
            subject_type="agent",
            subject_id="quality_scan",
            payload=payload,
            rationale=rationale,
            citations=citations,
            confidence=confidence,
        )

    def explain(self, ledger_id: str) -> dict[str, Any]:
        from src.ledger import get_decision

        rec = get_decision(ledger_id)
        return rec or {}

    @staticmethod
    def _confidence(firing: list[dict[str, Any]]) -> float:
        if not firing:
            return 0.2
        avg_spike = sum(float(a["spike_ratio"] or 0) for a in firing) / len(firing)
        return round(min(0.95, 0.4 + 0.1 * min(len(firing), 5) + 0.05 * avg_spike), 2)
