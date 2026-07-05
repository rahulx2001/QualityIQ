"""Smoke test: exercise the three priority agents end-to-end."""

from __future__ import annotations

from src.agents import (
    AgentContext,
    decide_and_emit,
    quality_agent,
    rca_agent,
    support_agent,
)
from src.data.warehouse import get_warehouse
from src.ledger import list_decisions, override_rate


def test_support_agent_runs() -> None:
    wh = get_warehouse()
    sample = wh.sample(200)
    if sample.empty:
        return
    ticket = sample.iloc[0].to_dict()
    ledger_id, decision = decide_and_emit(
        support_agent(), AgentContext(actor="test"), {"ticket": ticket}
    )
    assert ledger_id
    assert decision.workflow == "triage"
    assert decision.tier_at_decision in ("advisory", "autonomous")
    assert decision.confidence is not None and 0 <= decision.confidence <= 1
    assert decision.citations
    assert "ticket_id" in decision.payload


def test_rca_agent_on_cluster() -> None:
    wh = get_warehouse()
    clusters = wh.cluster_browser(limit=1)
    if not clusters:
        return
    c = clusters[0]
    ledger_id, decision = decide_and_emit(
        rca_agent(),
        AgentContext(actor="test"),
        {
            "cluster": {
                "product_sku": c["product_sku"],
                "component": c["component"],
                "region": c.get("region"),
                "ticket_count": c["ticket_count"],
            }
        },
    )
    assert ledger_id
    assert decision.workflow == "rca.cluster"
    assert decision.payload["narrative"]


def test_rca_agent_on_ticket() -> None:
    wh = get_warehouse()
    sample = wh.sample(50)
    if sample.empty:
        return
    t = sample.iloc[0].to_dict()
    ledger_id, decision = decide_and_emit(
        rca_agent(), AgentContext(actor="test"), {"ticket": t}
    )
    assert ledger_id
    assert decision.workflow == "rca.ticket"


def test_quality_agent_scan() -> None:
    ledger_id, decision = decide_and_emit(
        quality_agent(), AgentContext(actor="test"), {"limit": 20}
    )
    assert ledger_id
    assert decision.workflow == "quality.scan"
    assert "alerts" in decision.payload
    assert "thresholds" in decision.payload


def test_ledger_override_rate() -> None:
    rows = list_decisions(limit=10)
    assert rows
    rate = override_rate(agent_name="support", window_days=30)
    assert rate["agent_name"] == "support"
    assert "override_rate" in rate
