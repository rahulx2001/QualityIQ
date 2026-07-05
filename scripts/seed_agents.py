"""End-to-end smoke test for the three priority agents.

Exercises the closed loop:
    decide → ledger row → override → override rate → outcome

Run:
    python scripts/seed_agents.py

This script is the demo seed. It calls each of the three agents with
a real ticket (or full scan) and prints the resulting decision. It
also fires one override so the dashboard has data to show.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow `python scripts/seed_agents.py` from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agents import AgentContext, decide_and_emit
from src.agents.quality import QualityAgent
from src.agents.rca import RCAAgent
from src.agents.support import SupportAgent
from src.data.warehouse import get_warehouse
from src.ledger import (
    list_decisions,
    override_rate,
    record_outcome,
    record_override,
)


def banner(s: str) -> None:
    print("\n" + "=" * 64)
    print(s)
    print("=" * 64)


def pretty(d: dict, max_chars: int = 800) -> str:
    s = json.dumps(d, indent=2, default=str)
    return s if len(s) <= max_chars else s[:max_chars] + "..."


def main() -> int:
    banner("Initializing warehouse and ledger…")
    wh = get_warehouse()
    stats = wh.ticket_stats()
    print(
        f"  tickets={stats['total']}  critical={stats['critical']}  "
        f"repeats={stats['repeats']}  anomalies={stats['anomalies']}"
    )

    # Pick a real Critical ticket to demo the Support agent.
    sample = wh.sample(2000)
    critical = sample[
        (sample["severity"] == "Critical") & (sample["resolution"].notna())
    ]
    if critical.empty:
        critical = sample.head(1)
    ticket = critical.iloc[0].to_dict()

    # ── 1. Support Agent ─────────────────────────────────────────────
    banner("🥇 SUPPORT AGENT — Triage a critical ticket")
    support = SupportAgent()
    print(f"  mission: {support.personnel.mission}")
    print(f"  tier   : {support.personnel.current_tier}")
    print(
        f"  ticket : {ticket.get('ticket_id')}  "
        f"({ticket.get('product_name')}/{ticket.get('component')})"
    )
    print(f'  text   : "{(ticket.get("description") or "")[:100]}..."')
    ledger_id, decision = decide_and_emit(
        support, AgentContext(actor="user:demo"), {"ticket": ticket}
    )
    print(f"  ledger : {ledger_id}")
    print(f"  tier   : {decision.tier_at_decision}  confidence={decision.confidence}")
    print(f"  payload: {pretty(decision.payload, 600)}")
    print(f"  citations: {[c.get('ref') for c in decision.citations]}")

    # ── 2. RCA Agent — cluster ───────────────────────────────────────
    banner("🥈 RCA AGENT — Same-batch alert for a (product, component, region)")
    # Pick the biggest cluster from the cluster browser.
    clusters = wh.cluster_browser(limit=5)
    if not clusters:
        print("  no clusters available")
    else:
        c = clusters[0]
        rca = RCAAgent()
        cluster = {
            "product_sku": c["product_sku"],
            "product_name": c.get("product_name"),
            "component": c["component"],
            "region": c.get("region"),
            "ticket_count": c["ticket_count"],
        }
        print(f"  cluster: {cluster}")
        ledger_id2, decision2 = decide_and_emit(
            rca, AgentContext(actor="user:demo"), {"cluster": cluster}
        )
        print(f"  ledger : {ledger_id2}")
        print(
            f"  tier   : {decision2.tier_at_decision}  "
            f"confidence={decision2.confidence}"
        )
        print(f"  narrative: {decision2.payload.get('narrative')}")
        print(f"  fix    : {decision2.payload.get('recommended_fix')}")

    # ── 3. Quality Agent — full scan ─────────────────────────────────
    banner("🥉 QUALITY AGENT — Same-batch scan (window tuned to the data)")
    # The synthetic dataset spans 2025-01 → 2025-07. Anchor the scan to
    # the data's max date so the demo produces real alerts.
    import duckdb as _dd

    _con = wh._con
    max_date = _con.execute("SELECT MAX(date) FROM tickets").fetchone()[0]
    anchor = str(max_date)
    quality = QualityAgent()
    ledger_id3, decision3 = decide_and_emit(
        quality,
        AgentContext(actor="user:demo"),
        {
            "limit": 20,
            "window_days": 60,
            "baseline_days": 180,
            "reference_date": anchor,
        },
    )
    print(f"  anchor : {anchor} (latest ticket date in the dataset)")
    print(f"  ledger : {ledger_id3}")
    print(
        f"  firing : {decision3.payload['alerts_firing']} of "
        f"{decision3.payload['alerts_considered']} candidates"
    )
    if decision3.payload["alerts"]:
        a = decision3.payload["alerts"][0]
        print(
            f"  top    : {a['product_sku']}/{a['component']}/{a['region']}  "
            f"tickets={a['ticket_count']}  spike={a['spike_ratio']}x"
        )

    # ── 4. Override + outcome (close the loop) ───────────────────────
    banner("🔁 OVERRIDE — mark one decision as overridden, then record an outcome")
    record_override(
        ledger_id,
        reason="Severity feels too low; needs engineering review",
        by="user:demo",
    )
    rate = override_rate(agent_name="support", window_days=30)
    print(f"  support override rate (30d): {rate}")

    record_outcome(
        ledger_id,
        {
            "outcome_kind": "ticket.closed",
            "resolution": "Dispatched to engineering; root cause: bearing lubrication failure",
            "duration_hours": 18,
        },
    )
    print(f"  outcome recorded for {ledger_id}")

    # ── 5. Recent decisions ──────────────────────────────────────────
    banner("📜 RECENT DECISIONS (last 5)")
    for d in list_decisions(limit=5):
        print(
            f"  [{d['agent_name']}/{d['workflow']}] "
            f"tier={d['tier_at_decision']} "
            f"subject={d['subject_type']}:{d['subject_id']} "
            f"override={d['override']}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
