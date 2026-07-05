"""Action Ledger — the enterprise-sales weapon.

Every agent decision writes a row here **before** the side effect.
This is the architecture's Appendix D. It is the single source of
truth for:

  * What the AI did
  * On whose data
  * With what evidence
  * Whether the human agreed or overrode
  * What the outcome was

The dashboard's override rate, autonomy promotion, and audit view all
read from this table.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import duckdb
from src.config import settings

# ── Schema (DuckDB; same shape would port to Postgres in v2) ──────────
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS action_ledger (
    ledger_id            VARCHAR PRIMARY KEY,
    agent_name           VARCHAR NOT NULL,
    workflow             VARCHAR NOT NULL,
    tier_at_decision     VARCHAR NOT NULL,        -- 'advisory' | 'approve_first' | 'autonomous'
    subject_type         VARCHAR NOT NULL,        -- 'ticket' | 'cluster' | 'claim' | 'investigation' | 'agent'
    subject_id           VARCHAR NOT NULL,
    decision             JSON NOT NULL,           -- structured decision payload
    rationale            TEXT,                    -- human-readable, cited
    citations            JSON,                    -- list of evidence refs (click-to-verify)
    confidence           DOUBLE,
    proposed_at          TIMESTAMP NOT NULL,
    decided_at           TIMESTAMP,
    decided_by           VARCHAR,
    override             BOOLEAN NOT NULL DEFAULT FALSE,
    override_reason      TEXT,
    outcome              JSON,
    schema_version       INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_ledger_subject
    ON action_ledger (subject_type, subject_id);
CREATE INDEX IF NOT EXISTS idx_ledger_agent
    ON action_ledger (agent_name, workflow);
CREATE INDEX IF NOT EXISTS idx_ledger_proposed_at
    ON action_ledger (proposed_at DESC);
"""


_init_lock = __import__("threading").Lock()
_initialized = False


def _con() -> duckdb.DuckDBPyConnection:
    os.makedirs(os.path.dirname(settings.db_path), exist_ok=True)
    return duckdb.connect(settings.db_path)


def ensure_schema() -> None:
    global _initialized
    with _init_lock:
        if _initialized:
            return
        con = _con()
        for stmt in SCHEMA_SQL.strip().split(";"):
            s = stmt.strip()
            if s:
                con.execute(s)
        con.close()
        _initialized = True


@dataclass(frozen=True)
class DecisionPayload:
    """The structured decision a writer is about to log."""

    agent_name: str
    workflow: str  # e.g. 'triage', 'rca.generate', 'quality.alert'
    tier_at_decision: str  # 'advisory' | 'approve_first' | 'autonomous'
    subject_type: str
    subject_id: str
    decision: dict[str, Any]
    rationale: str
    citations: list[dict[str, Any]]
    confidence: float | None = None


# ── Writer ─────────────────────────────────────────────────────────────


def append(payload: DecisionPayload, *, decided_by: str | None = None) -> str:
    """Write a row to the ledger. Returns the ledger_id.

    Invariants enforced (architecture Appendix D):
      * autonomous tier → decided_at == proposed_at
      * approve_first   → decided_at >= proposed_at, decided_by is non-null
    """
    ensure_schema()
    ledger_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    decided_at = (
        now
        if payload.tier_at_decision == "autonomous"
        else (now if decided_by else None)
    )
    if payload.tier_at_decision == "approve_first" and not decided_by:
        # Approve-first must wait for human; don't fabricate a decided_at.
        decided_at = None

    con = _con()
    con.execute(
        """
        INSERT INTO action_ledger (
            ledger_id, agent_name, workflow, tier_at_decision,
            subject_type, subject_id,
            decision, rationale, citations, confidence,
            proposed_at, decided_at, decided_by, override, override_reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, FALSE, NULL)
        """,
        [
            ledger_id,
            payload.agent_name,
            payload.workflow,
            payload.tier_at_decision,
            payload.subject_type,
            payload.subject_id,
            json.dumps(payload.decision),
            payload.rationale,
            json.dumps(payload.citations),
            payload.confidence,
            now,
            decided_at,
            decided_by,
        ],
    )
    con.close()
    return ledger_id


def record_override(ledger_id: str, *, reason: str, by: str) -> None:
    """Mark a decision as overridden. Idempotent (last override wins)."""
    ensure_schema()
    if not reason or not reason.strip():
        raise ValueError("override reason is required")
    con = _con()
    con.execute(
        """
        UPDATE action_ledger
        SET override = TRUE,
            override_reason = ?,
            decided_by = COALESCE(decided_by, ?),
            decided_at = COALESCE(decided_at, ?)
        WHERE ledger_id = ?
        """,
        [reason.strip(), by, datetime.now(timezone.utc), ledger_id],
    )
    con.close()


def record_outcome(ledger_id: str, outcome: dict[str, Any]) -> None:
    """Record the actual outcome of a decision (the closed-loop arrow)."""
    ensure_schema()
    con = _con()
    con.execute(
        "UPDATE action_ledger SET outcome = ? WHERE ledger_id = ?",
        [json.dumps(outcome), ledger_id],
    )
    con.close()
