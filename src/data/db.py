from __future__ import annotations

import os
from datetime import datetime
from uuid import uuid4

import duckdb

from src.config import settings


def get_connection():
    """Ops DB: Claude cache, cost ledger, cluster summaries (separate from QUBOT_DB warehouse)."""
    os.makedirs(os.path.dirname(settings.ops_db_path), exist_ok=True)
    return duckdb.connect(settings.ops_db_path)


def init_db():
    """Initialize the database schema."""
    conn = get_connection()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS claude_logs (
        request_id VARCHAR PRIMARY KEY,
        prompt_hash VARCHAR,
        tokens_used INTEGER,
        cost_est DECIMAL,
        latency_ms INTEGER,
        tag VARCHAR DEFAULT 'adhoc',
        created_at TIMESTAMP
    )
    """)

    # Migrate older ops DBs that predate the tag column (§1.1 ledger attribution).
    cols = {r[0] for r in conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'claude_logs'"
    ).fetchall()}
    if "tag" not in cols:
        conn.execute("ALTER TABLE claude_logs ADD COLUMN tag VARCHAR DEFAULT 'adhoc'")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS cluster_summaries (
        cluster_id INTEGER PRIMARY KEY,
        summary TEXT,
        root_cause TEXT,
        recommendations TEXT,
        created_at TIMESTAMP
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS prompt_cache (
        cache_key VARCHAR PRIMARY KEY,
        response TEXT,
        tokens_used INTEGER,
        created_at TIMESTAMP
    )
    """)

    conn.close()
    print("Database initialized successfully.")


def log_claude_call(
    prompt_hash: str,
    tokens_used: int,
    cost_est: float,
    latency_ms: int,
    *,
    tag: str = "adhoc",
):
    """Write a Claude audit record without raw prompt or completion text."""
    init_db()
    conn = get_connection()
    conn.execute("""
    INSERT INTO claude_logs (request_id, prompt_hash, tokens_used, cost_est, latency_ms, tag, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (str(uuid4()), prompt_hash, tokens_used, cost_est, latency_ms, tag, datetime.now()))
    conn.close()


def get_today_claude_cost() -> float:
    """Return today's estimated Claude spend for budget enforcement."""
    conn = get_connection()
    result = conn.execute("""
    SELECT COALESCE(SUM(cost_est), 0) FROM claude_logs
    WHERE created_at >= CURRENT_DATE
    """).fetchone()
    conn.close()
    return float(result[0] or 0)


def cache_response(key: str, response: str, tokens: int):
    """Cache a Claude response."""
    conn = get_connection()
    conn.execute("""
    INSERT OR REPLACE INTO prompt_cache (cache_key, response, tokens_used, created_at)
    VALUES (?, ?, ?, ?)
    """, (key, response, tokens, datetime.now()))
    conn.close()


def get_cached_response(key: str):
    """Get a cached response if it exists."""
    conn = get_connection()
    result = conn.execute("SELECT response FROM prompt_cache WHERE cache_key = ?", (key,)).fetchone()
    conn.close()
    return result[0] if result else None


if __name__ == "__main__":
    init_db()