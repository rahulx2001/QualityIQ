"""Read side of the Action Ledger.

Used by the dashboard (override rate, decision log, promotion job).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import duckdb
from src.config import settings
from src.ledger.writer import _con, ensure_schema


def _rows(sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
    ensure_schema()
    con = _con()
    try:
        rs = con.execute(sql, params or [])
        cols = [d[0] for d in rs.description]
        return [dict(zip(cols, r, strict=False)) for r in rs.fetchall()]
    finally:
        con.close()


def list_decisions(
    *,
    agent_name: str | None = None,
    workflow: str | None = None,
    subject_type: str | None = None,
    subject_id: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    clauses = []
    params: list[Any] = []
    if agent_name:
        clauses.append("agent_name = ?")
        params.append(agent_name)
    if workflow:
        clauses.append("workflow = ?")
        params.append(workflow)
    if subject_type:
        clauses.append("subject_type = ?")
        params.append(subject_type)
    if subject_id:
        clauses.append("subject_id = ?")
        params.append(subject_id)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = f"""
        SELECT ledger_id, agent_name, workflow, tier_at_decision,
               subject_type, subject_id,
               decision, rationale, citations, confidence,
               proposed_at, decided_at, decided_by, override, override_reason,
               outcome
        FROM action_ledger
        {where}
        ORDER BY proposed_at DESC
        LIMIT ?
    """
    params.append(limit)
    rows = _rows(sql, params)
    for r in rows:
        if isinstance(r.get("decision"), str):
            try:
                r["decision"] = json.loads(r["decision"])
            except Exception:
                pass
        if isinstance(r.get("citations"), str):
            try:
                r["citations"] = json.loads(r["citations"])
            except Exception:
                pass
        if isinstance(r.get("outcome"), str):
            try:
                r["outcome"] = json.loads(r["outcome"])
            except Exception:
                pass
    return rows


def get_decision(ledger_id: str) -> dict[str, Any] | None:
    rows = list_decisions(limit=1)
    # Re-query with id filter; list_decisions above is wrong for the
    # generic call. Use a direct query here.
    ensure_schema()
    con = _con()
    try:
        rs = con.execute("SELECT * FROM action_ledger WHERE ledger_id = ?", [ledger_id])
        row = rs.fetchone()
        if not row:
            return None
        cols = [d[0] for d in rs.description]
        rec = dict(zip(cols, row, strict=False))
        for k in ("decision", "citations", "outcome"):
            v = rec.get(k)
            if isinstance(v, str):
                try:
                    rec[k] = json.loads(v)
                except Exception:
                    pass
        return rec
    finally:
        con.close()


def override_rate(*, agent_name: str, window_days: int = 30) -> dict[str, Any]:
    """Trust metric. Powers the override dashboard and promotion job."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    rows = _rows(
        """
        SELECT
            COUNT(*) AS total_decisions,
            SUM(CASE WHEN override THEN 1 ELSE 0 END) AS overrides
        FROM action_ledger
        WHERE agent_name = ?
          AND proposed_at >= ?
          AND tier_at_decision IN ('approve_first', 'autonomous')
        """,
        [agent_name, cutoff],
    )
    total = int(rows[0]["total_decisions"] or 0) if rows else 0
    overrides = int(rows[0]["overrides"] or 0) if rows else 0
    rate = (overrides / total) if total else 0.0
    return {
        "agent_name": agent_name,
        "window_days": window_days,
        "total_decisions": total,
        "overrides": overrides,
        "override_rate": round(rate, 4),
    }


def top_override_reasons(
    *, agent_name: str | None = None, limit: int = 10
) -> list[dict[str, Any]]:
    clauses = ["override = TRUE", "override_reason IS NOT NULL"]
    params: list[Any] = []
    if agent_name:
        clauses.append("agent_name = ?")
        params.append(agent_name)
    sql = f"""
        SELECT override_reason, COUNT(*) AS n
        FROM action_ledger
        WHERE {" AND ".join(clauses)}
        GROUP BY override_reason
        ORDER BY n DESC
        LIMIT ?
    """
    params.append(limit)
    return _rows(sql, params)


def promotion_candidates() -> list[dict[str, Any]]:
    """Surface agents that are close to the next autonomy tier.

    Promotion rules (architecture Appendix E):
      * approve_first → autonomous:  min_decisions=500, max_override_rate_60d=0.03
      * advisory       → approve_first: min_decisions=200, max_override_rate_30d=0.08
    """
    rows = _rows(
        """
        SELECT agent_name, tier_at_decision,
               COUNT(*) AS decisions,
               AVG(CASE WHEN override THEN 1.0 ELSE 0.0 END) AS override_rate
        FROM action_ledger
        WHERE proposed_at >= ? AND tier_at_decision IN ('advisory', 'approve_first')
        GROUP BY agent_name, tier_at_decision
        """,
        [datetime.now(timezone.utc) - timedelta(days=60)],
    )
    out = []
    for r in rows:
        tier = r["tier_at_decision"]
        rate = float(r["override_rate"] or 0)
        decisions = int(r["decisions"])
        eligible = False
        next_tier = None
        if tier == "advisory" and decisions >= 200 and rate <= 0.08:
            eligible = True
            next_tier = "approve_first"
        elif tier == "approve_first" and decisions >= 500 and rate <= 0.03:
            eligible = True
            next_tier = "autonomous"
        if eligible:
            out.append(
                {
                    "agent_name": r["agent_name"],
                    "current_tier": tier,
                    "next_tier": next_tier,
                    "decisions": decisions,
                    "override_rate": round(rate, 4),
                }
            )
    return out
