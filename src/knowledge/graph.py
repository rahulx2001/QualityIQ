"""Knowledge Graph — DuckDB schema and connection helpers.

The graph is materialised in two generic tables:

    kg_nodes(id, node_type, canonical_key, display_name, attributes, created_at)
    kg_edges(id, src_node_id, edge_type, dst_node_id,
             weight, confidence, attributes, observed_at, ticket_id)

This shape is the *contract* — swapping DuckDB for Postgres + pgvector
later is a one-file change. All accessors go through `connection()` and
the helpers in this module.

Idempotency: `rebuild()` drops and recreates the kg tables from the
underlying ticket + dimension data, then runs the extractors. The
build is logged to `kg_build_log`.
"""

from __future__ import annotations

import logging
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator

import duckdb

from src.config import settings

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_initialized = False

KG_NODES_DDL = """
CREATE TABLE IF NOT EXISTS kg_nodes (
    id              VARCHAR PRIMARY KEY,
    node_type       VARCHAR NOT NULL,
    canonical_key   VARCHAR NOT NULL,
    display_name    VARCHAR NOT NULL,
    attributes      JSON,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (node_type, canonical_key)
);
CREATE INDEX IF NOT EXISTS idx_kg_nodes_type      ON kg_nodes (node_type);
CREATE INDEX IF NOT EXISTS idx_kg_nodes_key       ON kg_nodes (canonical_key);
"""

KG_EDGES_DDL = """
CREATE TABLE IF NOT EXISTS kg_edges (
    id              VARCHAR PRIMARY KEY,
    src_node_id     VARCHAR NOT NULL,
    edge_type       VARCHAR NOT NULL,
    dst_node_id     VARCHAR NOT NULL,
    weight          DOUBLE DEFAULT 1.0,
    confidence      DOUBLE DEFAULT 1.0,
    attributes      JSON,
    observed_at     TIMESTAMP,
    ticket_id       VARCHAR,
    UNIQUE (src_node_id, edge_type, dst_node_id, ticket_id)
);
CREATE INDEX IF NOT EXISTS idx_kg_edges_src_type  ON kg_edges (src_node_id, edge_type);
CREATE INDEX IF NOT EXISTS idx_kg_edges_dst_type  ON kg_edges (dst_node_id, edge_type);
CREATE INDEX IF NOT EXISTS idx_kg_edges_type      ON kg_edges (edge_type);
CREATE INDEX IF NOT EXISTS idx_kg_edges_ticket    ON kg_edges (ticket_id);
"""

KG_BUILD_LOG_DDL = """
CREATE TABLE IF NOT EXISTS kg_build_log (
    build_id        VARCHAR PRIMARY KEY,
    started_at      TIMESTAMP NOT NULL,
    finished_at     TIMESTAMP,
    node_count      INTEGER,
    edge_count      INTEGER,
    source          VARCHAR,
    status          VARCHAR,
    notes           VARCHAR
);
"""

# The destructive DDL is exposed separately so `init_schema(force=True)`
# can be called explicitly when the schema changes. Do NOT call it
# implicitly on every read — that wipes the graph.
KG_NODES_DROP = "DROP TABLE IF EXISTS kg_nodes"
KG_EDGES_DROP = "DROP TABLE IF EXISTS kg_edges"
KG_BUILD_LOG_DROP = "DROP TABLE IF EXISTS kg_build_log"


def _connect() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(settings.db_path)


def _ensure_init() -> None:
    """Create the kg tables on first use (idempotent)."""
    global _initialized
    with _lock:
        if _initialized:
            return
        con = _connect()
        try:
            con.execute(KG_NODES_DDL)
            con.execute(KG_EDGES_DDL)
            con.execute(KG_BUILD_LOG_DDL)
            _initialized = True
        finally:
            con.close()


@contextmanager
def connection() -> Iterator[duckdb.DuckDBPyConnection]:
    """Yield a DuckDB connection with the kg schema ready."""
    _ensure_init()
    con = _connect()
    try:
        yield con
    finally:
        con.close()


def is_built() -> bool:
    with connection() as con:
        row = con.execute("SELECT COUNT(*) FROM kg_nodes").fetchone()
    return bool(row and row[0] > 0)


def stats() -> dict[str, Any]:
    """High-level counts: nodes by type, edges by type, build info."""
    with connection() as con:
        node_rows = con.execute(
            "SELECT node_type, COUNT(*) FROM kg_nodes GROUP BY node_type ORDER BY 2 DESC"
        ).fetchall()
        edge_rows = con.execute(
            "SELECT edge_type, COUNT(*) FROM kg_edges GROUP BY edge_type ORDER BY 2 DESC"
        ).fetchall()
        last_build = con.execute(
            "SELECT build_id, started_at, finished_at, status, notes "
            "FROM kg_build_log ORDER BY started_at DESC LIMIT 1"
        ).fetchone()
    return {
        "node_counts": [{"node_type": nt, "count": int(c)} for nt, c in node_rows],
        "edge_counts": [{"edge_type": et, "count": int(c)} for et, c in edge_rows],
        "last_build": (
            {
                "build_id": last_build[0],
                "started_at": _iso(last_build[1]),
                "finished_at": _iso(last_build[2]),
                "status": last_build[3],
                "notes": last_build[4],
            }
            if last_build
            else None
        ),
    }


def _iso(v: Any) -> str | None:
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return str(v)


def drop_all() -> None:
    """Wipe the graph data (used by the rebuild script).

    We drop the *data* tables (nodes, edges) but keep `kg_build_log`
    so the build history survives a rebuild. If the schema itself
    needs to change, drop kg_build_log manually (or delete the file).
    """
    global _initialized
    with connection() as con:
        con.execute(KG_NODES_DROP)
        con.execute(KG_EDGES_DROP)
    # Force _ensure_init to re-run the DDL next time `connection()`
    # is entered, so the empty tables are recreated ready for inserts.
    _initialized = False


def start_build(source: str = "etl") -> str:
    import uuid

    bid = str(uuid.uuid4())
    with connection() as con:
        con.execute(
            "INSERT INTO kg_build_log (build_id, started_at, source, status) "
            "VALUES (?, ?, ?, 'running')",
            [bid, datetime.utcnow(), source],
        )
    return bid


def finish_build(build_id: str, *, notes: str = "") -> None:
    with connection() as con:
        n = con.execute("SELECT COUNT(*) FROM kg_nodes").fetchone()[0]
        e = con.execute("SELECT COUNT(*) FROM kg_edges").fetchone()[0]
        con.execute(
            "UPDATE kg_build_log "
            "SET finished_at = ?, node_count = ?, edge_count = ?, "
            "    status = 'ok', notes = ? "
            "WHERE build_id = ?",
            [datetime.utcnow(), int(n), int(e), notes, build_id],
        )
