"""Support Agent — the first concrete agent.

Mission: resolve or perfectly triage every inbound issue.
Autonomy : Autonomous (with confidence-gated fallback in v2.1).
Outputs  : structured ticket, drafted customer reply, dispatch recommendation.

No-ML approach (the architecture's `// ML-DEFERRABLE` seam):
  * regex/keyword symptom extraction   (src/nlp/symptoms.py)
  * rule-based severity                (src/nlp/severity.py)
  * cluster-similar from warehouse     (src/data/warehouse.py)
  * Claude narrative with cited evidence (src/ai/claude_client.py)

v2.1 replaces the rule-based layers with a sentence-transformer
classifier; the Decision shape does not change.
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
from src.ml_runtime import (
    get_anomaly_detector,
    get_cluster_grouper,
    get_severity_scorer,
    get_symptom_extractor,
)
from src.security import sanitize_log

logger = logging.getLogger(__name__)


class SupportAgent:
    name = "support"
    personnel = PersonnelFile(
        name="support",
        mission="Resolve or perfectly triage every inbound issue.",
        scope=(
            "Triage inbound tickets, extract symptoms, score severity, "
            "surface similar past tickets, draft a customer reply, "
            "recommend dispatch."
        ),
        current_tier=AUTONOMOUS,
        review_kpis=[
            "triage_time_seconds",
            "truck_roll_deflection_rate",
            "customer_csat",
            "override_rate_30d",
        ],
        promote_to=None,
    )

    def decide(self, ctx: AgentContext, subject: dict[str, Any]) -> Decision:
        ticket = subject.get("ticket") or {}
        description: str = ticket.get("description", "")
        product_sku: str = ticket.get("product_sku", "")
        component: str = ticket.get("component", "")
        ticket_id: str = ticket.get("ticket_id", "unknown")

        symptoms = get_symptom_extractor().extract(
            description, known_component=component
        )
        repeat_count = self._repeat_count(ticket)
        severity = get_severity_scorer().score(
            description,
            word_count=len(description.split()),
            repeat_count=repeat_count,
            age_months=ticket.get("age_months"),
        )
        symptom_keyword = symptoms.symptoms[0] if symptoms.symptoms else None
        similar = get_warehouse().similar_tickets(
            product_sku=product_sku,
            component=component or (symptoms.component_hint or ""),
            symptom_keyword=symptom_keyword,
            exclude_ticket_id=ticket_id,
            limit=3,
        )

        needs_dispatch = (
            severity.severity in ("Medium", "Critical") or repeat_count >= 1
        )
        if symptoms.symptoms and "smoke_burn" in symptoms.symptoms:
            needs_dispatch = True

        reply = self._draft_reply(ticket, symptoms, severity, similar)
        confidence = round(0.5 * severity.confidence + 0.5 * symptoms.confidence, 2)
        tier = AUTONOMOUS if confidence >= 0.5 else ADVISORY

        payload = {
            "ticket_id": ticket_id,
            "symptoms": symptoms.to_dict(),
            "severity": severity.to_dict(),
            "similar_tickets": [t["ticket_id"] for t in similar],
            "needs_dispatch": needs_dispatch,
            "draft_reply": reply,
        }
        citations = self._citations(ticket, similar)
        rationale = self._rationale(symptoms, severity, similar, needs_dispatch)

        logger.info(
            sanitize_log(
                f"support decide ticket={ticket_id} sev={severity.severity} conf={confidence}"
            )
        )
        return Decision(
            workflow="triage",
            tier_at_decision=tier,
            subject_type="ticket",
            subject_id=ticket_id,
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
    def _repeat_count(ticket: dict[str, Any]) -> int:
        return 1 if str(ticket.get("is_repeat", "")).lower() == "true" else 0

    @staticmethod
    def _draft_reply(ticket, symptoms, severity, similar):
        product = ticket.get("product_name", "your unit")
        component = ticket.get("component", "the affected component")
        symptom_list = (
            ", ".join(symptoms.symptoms) if symptoms.symptoms else "the issue"
        )
        resolution_hint = ""
        if similar and similar[0].get("resolution"):
            resolution_hint = (
                f" Based on {len(similar)} similar past cases on {product}, "
                f"the most common fix was: {similar[0]['resolution']}."
            )
        if severity.severity == "Critical":
            opener = (
                "We've flagged this as a safety-critical issue and have "
                "already escalated to our engineering team. "
            )
        elif severity.severity == "Medium":
            opener = "Thanks for reaching out. "
        else:
            opener = "Thanks for letting us know. "

        return (
            f"{opener}We've recorded that your {product} is showing "
            f"{symptom_list} related to the {component}.{resolution_hint} "
            "We'll keep you posted on next steps."
        )

    @staticmethod
    def _citations(ticket, similar):
        out = [
            {
                "type": "ticket",
                "ref": f"ticket://{ticket.get('ticket_id', '')}",
                "label": "Source ticket",
            }
        ]
        for t in similar:
            out.append(
                {
                    "type": "ticket",
                    "ref": f"ticket://{t['ticket_id']}",
                    "label": f"Similar past case: {t.get('product_name')} / {t.get('component')}",
                    "match": f"{(t.get('description') or '')[:80]}...",
                    "resolution": t.get("resolution"),
                }
            )
        return out

    @staticmethod
    def _rationale(symptoms, severity, similar, needs_dispatch):
        parts = [
            f"Extracted {len(symptoms.symptoms)} symptom(s) "
            f"({', '.join(symptoms.symptoms) if symptoms.symptoms else 'unspecified'}).",
            f"Rule-based severity: {severity.severity} (score={severity.score:.2f}, "
            f"signals={', '.join(severity.signals[:3])}).",
        ]
        if similar:
            parts.append(
                f"Found {len(similar)} similar resolved ticket(s) on the same "
                f"product/component — surfacing the most recent."
            )
        else:
            parts.append("No similar past tickets on this product/component.")
        parts.append(f"Dispatch recommended: {needs_dispatch}.")
        return " ".join(parts)
