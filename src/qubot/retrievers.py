"""Retriever registry (v3 §5) — the whole "framework", ~param-model + function per source.

Discipline enforced here:
  - read-only connections ALWAYS (injection blast radius + writer-lock safety, §5.3)
  - values are bound `?` parameters; identifiers (group_by) validated against an allowlist
    derived from the frozen context/schemas/*.md (§5.4)
  - every retriever returns Evidence(rows, citable_ids, sql) — the DB computes the numbers.
"""
from __future__ import annotations

import os
import re
import time
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Callable

import duckdb
from pydantic import BaseModel, Field

from src.qubot.schemas import Evidence, Filters

# QUBOT_DB lets the eval point at the committed fixture (§10.1) without code changes.
DB_PATH = os.getenv("QUBOT_DB", "data/nhtsa.duckdb")
_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "context" / "schemas"
_COL_ROW = re.compile(r"^\|\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\|")
ANALYSIS_FLOOR = date(2015, 1, 1)  # mandatory_filters.md


# ─────────────────────────── connection + identifiers ─────────────────────


def _conn() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(DB_PATH, read_only=True)  # ALWAYS read-only (§5.3)


def load_columns_from_context_schemas() -> dict[str, set[str]]:
    """Column allowlist per table, parsed from the frozen schema files (closed loop §6)."""
    out: dict[str, set[str]] = {}
    for md in _SCHEMA_DIR.glob("*.md"):
        cols: set[str] = set()
        for line in md.read_text(encoding="utf-8").splitlines():
            m = _COL_ROW.match(line.strip())
            if m and m.group(1).lower() != "column":
                cols.add(m.group(1))
        out[md.stem] = cols
    return out


SCHEMA_COLUMNS = load_columns_from_context_schemas()
ALLOWED_GROUP_BY = SCHEMA_COLUMNS.get("complaints", set())  # sql_aggregate groups complaints


def _safe_ident(col: str) -> str:
    if col not in ALLOWED_GROUP_BY:
        raise ValueError(f"unknown column: {col!r}")
    return col


@lru_cache(maxsize=1)
def data_as_of() -> date:
    """Max ingest date — stamped on EVERY answer (§8.3). One cached query."""
    con = _conn()
    try:
        val = con.execute("SELECT max(date_received) FROM complaints").fetchone()[0]
    finally:
        con.close()
    return val if isinstance(val, date) else date.fromisoformat(str(val)[:10])


def _ids(rows: list[dict], col: str) -> list[str]:
    seen, out = set(), []
    for r in rows:
        v = r.get(col)
        if v is not None and str(v) not in seen:
            seen.add(str(v))
            out.append(str(v))
    return out


# ────────────────────────────── param models ──────────────────────────────


class SqlAggregateParams(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    group_by: list[str] = Field(default_factory=lambda: ["component"])
    limit: int = Field(10, le=50)


class SpikesInWindowParams(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    min_zscore: float = 3.0
    make: str | None = None
    limit: int = Field(10, le=50)


class SimilarComplaintsParams(BaseModel):
    anchor_odi: str | None = None
    anchor_text: str | None = None
    limit: int = Field(5, le=25)


class ClusterThemesParams(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(5, le=25)


class BacktestProofParams(BaseModel):
    recall_id: str | None = None
    component: str | None = None
    model: str | None = None
    only_caught: bool = False


# ───────────────────────── filter WHERE builder ───────────────────────────


def _complaint_where(f: Filters) -> tuple[str, list]:
    clauses = ["date_received IS NOT NULL", "date_received >= ?"]
    params: list = [ANALYSIS_FLOOR]
    if f.make:
        clauses.append("make = ?"); params.append(f.make)
    if f.model:
        clauses.append("model = ?"); params.append(f.model)
    if f.model_year:
        clauses.append("model_year = ?"); params.append(f.model_year)
    if f.component:
        clauses.append("component = ?"); params.append(f.component)
    if f.date_from:
        clauses.append("date_received >= ?"); params.append(f.date_from)
    if f.date_to:
        clauses.append("date_received <= ?"); params.append(f.date_to)
    if f.odi_number:
        clauses.append("odi_number = ?"); params.append(int(f.odi_number))
    return " AND ".join(clauses), params


# ──────────────────────────────── retrievers ──────────────────────────────


def sql_aggregate(params: SqlAggregateParams) -> Evidence:
    group_cols = [_safe_ident(c) for c in (params.group_by or ["component"])]
    where, wparams = _complaint_where(params.filters)
    gsql = ", ".join(group_cols)
    sql = (
        f"SELECT {gsql}, count(*) AS complaint_count "
        f"FROM complaints WHERE {where} "
        f"GROUP BY {gsql} ORDER BY complaint_count DESC LIMIT ?"
    )
    con = _conn()
    try:
        rows = [dict(zip([*group_cols, "complaint_count"], r))
                for r in con.execute(sql, [*wparams, params.limit]).fetchall()]
        # Sample citable ODI numbers for the same filter (so the narrator can cite).
        sample_sql = (
            f"SELECT odi_number FROM complaints WHERE {where} "
            f"ORDER BY date_received DESC LIMIT 10"
        )
        sample = [str(r[0]) for r in con.execute(sample_sql, wparams).fetchall()]
    finally:
        con.close()
    return Evidence(retriever="sql_aggregate", rows=rows, citable_ids=sample, sql=sql)


def spikes_in_window(params: SpikesInWindowParams) -> Evidence:
    date_to = params.date_to or data_as_of()
    # Default "recent" window = 90 days. NHTSA ingestion lag makes a 30-day window frequently
    # empty; 90d matches the v_recent_90d_spikes view and is what "recent" honestly means here.
    date_from = params.date_from or (date_to - timedelta(days=90))
    clauses = ["week >= ?", "week <= ?", "z_score >= ?"]
    wparams: list = [date_from, date_to, params.min_zscore]
    if params.make:
        clauses.append("make = ?"); wparams.append(params.make)
    where = " AND ".join(clauses)
    sql = (
        "SELECT make, model, component, week, complaint_count, round(z_score,2) AS z_score "
        f"FROM weekly_anomalies WHERE {where} "
        "ORDER BY z_score DESC LIMIT ?"
    )
    con = _conn()
    try:
        cols = ["make", "model", "component", "week", "complaint_count", "z_score"]
        rows = [dict(zip(cols, r)) for r in con.execute(sql, [*wparams, params.limit]).fetchall()]
        citable: list[str] = []
        if rows:
            top = rows[0]
            csample = con.execute(
                "SELECT odi_number FROM complaints "
                "WHERE make=? AND model=? AND component=? "
                "AND date_received >= ? AND date_received <= ? "
                "ORDER BY date_received DESC LIMIT 5",
                [top["make"], top["model"], top["component"],
                 top["week"] - timedelta(days=7), top["week"] + timedelta(days=7)],
            ).fetchall()
            citable = [str(r[0]) for r in csample]
    finally:
        con.close()
    return Evidence(retriever="spikes_in_window", rows=rows, citable_ids=citable, sql=sql)


def similar_complaints(params: SimilarComplaintsParams) -> Evidence:
    """Cluster-based similarity: anchor -> theme cluster -> other complaints in it."""
    con = _conn()
    try:
        cluster_id = None
        if params.anchor_odi:
            row = con.execute(
                "SELECT cluster_id FROM cluster_assignments WHERE odi_number = ?",
                [int(params.anchor_odi)],
            ).fetchone()
            cluster_id = row[0] if row else None
        elif params.anchor_text:
            # Pick the cluster whose top_terms overlap the anchor text the most.
            words = set(re.findall(r"[a-zA-Z]{3,}", params.anchor_text.lower()))
            best, best_score = None, 0
            for cid, terms in con.execute("SELECT cluster_id, top_terms FROM clusters").fetchall():
                tset = set(re.findall(r"[a-zA-Z]{3,}", terms.lower()))
                score = len(words & tset)
                if score > best_score:
                    best, best_score = cid, score
            cluster_id = best
        if cluster_id is None:
            return Evidence(retriever="similar_complaints", rows=[], citable_ids=[], sql="")
        sql = (
            "SELECT c.odi_number, c.make, c.model, c.component, "
            "substr(c.summary,1,160) AS summary "
            "FROM complaints c JOIN cluster_assignments a USING (odi_number) "
            "WHERE a.cluster_id = ? AND c.odi_number <> ? "
            "ORDER BY c.date_received DESC LIMIT ?"
        )
        anchor = int(params.anchor_odi) if params.anchor_odi else -1
        cols = ["odi_number", "make", "model", "component", "summary"]
        rows = [dict(zip(cols, r))
                for r in con.execute(sql, [cluster_id, anchor, params.limit]).fetchall()]
    finally:
        con.close()
    return Evidence(retriever="similar_complaints", rows=rows,
                    citable_ids=_ids(rows, "odi_number"), sql=sql)


def cluster_themes(params: ClusterThemesParams) -> Evidence:
    where, wparams = _complaint_where(params.filters)
    # qualify the base complaint filter columns with alias c. FIRST, then append the
    # already-qualified date binds (avoids double-prefixing to c.c.date_received).
    where_q = re.sub(r"\b(date_received|make|model|model_year|component|odi_number)\b",
                     r"c.\1", where)
    if params.date_from:
        where_q += " AND c.date_received >= ?"; wparams.append(params.date_from)
    if params.date_to:
        where_q += " AND c.date_received <= ?"; wparams.append(params.date_to)
    sql = (
        "SELECT cl.cluster_id, cl.theme_label, cl.top_terms, count(*) AS complaint_count "
        "FROM complaints c JOIN cluster_assignments a USING (odi_number) "
        "JOIN clusters cl ON cl.cluster_id = a.cluster_id "
        f"WHERE {where_q} "
        "GROUP BY cl.cluster_id, cl.theme_label, cl.top_terms "
        "ORDER BY complaint_count DESC LIMIT ?"
    )
    con = _conn()
    try:
        cols = ["cluster_id", "theme_label", "top_terms", "complaint_count"]
        rows = [dict(zip(cols, r)) for r in con.execute(sql, [*wparams, params.limit]).fetchall()]
        citable: list[str] = []
        if rows:
            top_cid = rows[0]["cluster_id"]
            csample = con.execute(
                "SELECT c.odi_number FROM complaints c "
                "JOIN cluster_assignments a USING (odi_number) "
                f"WHERE a.cluster_id = ? AND {where_q} "
                "ORDER BY c.date_received DESC LIMIT 5",
                [top_cid, *wparams],
            ).fetchall()
            citable = [str(r[0]) for r in csample]
    finally:
        con.close()
    return Evidence(retriever="cluster_themes", rows=rows, citable_ids=citable, sql=sql)


def backtest_proof(params: BacktestProofParams) -> Evidence:
    clauses, wparams = ["1=1"], []
    if params.recall_id:
        clauses.append("recall_id = ?"); wparams.append(params.recall_id)
    if params.component:
        clauses.append("component = ?"); wparams.append(params.component)
    if params.model:
        clauses.append("model = ?"); wparams.append(params.model)
    if params.only_caught:
        clauses.append("caught = TRUE")
    where = " AND ".join(clauses)
    sql = (
        "SELECT recall_id, make, model, component, alert_date, recall_date, "
        "lead_days, caught FROM backtest_results "
        f"WHERE {where} ORDER BY caught DESC, lead_days DESC NULLS LAST LIMIT 50"
    )
    con = _conn()
    try:
        cols = ["recall_id", "make", "model", "component", "alert_date",
                "recall_date", "lead_days", "caught"]
        rows = [dict(zip(cols, r)) for r in con.execute(sql, wparams).fetchall()]
        # Scoreboard: let the DB (not the LLM) compute the summary statistics.
        if params.only_caught:
            stat = con.execute(
                f"SELECT median(lead_days), count(*), min(lead_days), max(lead_days) "
                f"FROM backtest_results WHERE {where}", wparams,
            ).fetchone()
            if stat and stat[1]:
                summary = {"kind": "summary",
                           "median_lead_days": round(float(stat[0]), 1),
                           "caught_count": int(stat[1]),
                           "min_lead_days": float(stat[2]),
                           "max_lead_days": float(stat[3])}
                rows = [summary, *rows]
    finally:
        con.close()
    return Evidence(retriever="backtest_proof", rows=rows,
                    citable_ids=_ids(rows, "recall_id"), sql=sql)


# ───────────────────────────────── registry ───────────────────────────────

RETRIEVERS: dict[str, tuple[type[BaseModel], Callable[..., Evidence]]] = {
    "sql_aggregate":      (SqlAggregateParams,      sql_aggregate),
    "spikes_in_window":   (SpikesInWindowParams,    spikes_in_window),
    "similar_complaints": (SimilarComplaintsParams, similar_complaints),
    "cluster_themes":     (ClusterThemesParams,     cluster_themes),
    "backtest_proof":     (BacktestProofParams,     backtest_proof),
}


def run_retriever(name: str, raw_params: dict) -> tuple[Evidence, dict, int]:
    """Validate params against the registered model, execute, return (evidence, params, ms)."""
    if name not in RETRIEVERS:
        raise ValueError(f"unknown retriever: {name!r}")
    model, fn = RETRIEVERS[name]
    params = model(**raw_params)
    started = time.time()
    evidence = fn(params)
    elapsed_ms = int((time.time() - started) * 1000)
    return evidence, params.model_dump(mode="json"), elapsed_ms
