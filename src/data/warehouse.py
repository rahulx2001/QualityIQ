"""Data warehouse helpers.

This is the read side of the system. For v2 we use DuckDB (already in the
project) as the canonical store; the same query interface is what would
sit in front of Postgres + pgvector in v2 (the architecture's Task 11).

Why DuckDB now: zero infra, ships with the repo, queries the cleaned CSV
fast. The query functions in this module are the *contract* — swapping
DuckDB for Postgres later is a one-file change.
"""

from __future__ import annotations

import os
import threading
from functools import lru_cache
from typing import Any

import duckdb
import pandas as pd
from src.config import settings

_lock = threading.Lock()
_initialized = False


def _cleaned_csv_path() -> str:
    """Path to the preprocessed tickets. Falls back to raw if missing."""
    processed = "data/processed/tickets_cleaned.csv"
    return processed if os.path.exists(processed) else "data/raw/tickets.csv"


def _connect() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(settings.db_path)


@lru_cache(maxsize=1)
def get_warehouse() -> "Warehouse":
    return Warehouse()


class Warehouse:
    """Typed read interface over the tickets dataset.

    All methods are tenant-agnostic in v2 (single-tenant POC). Tenant
    filtering is added in v1.1 by passing a `tenant_id` to every method.
    """

    def __init__(self) -> None:
        self._ensure_init()
        self._con = _connect()

    @staticmethod
    def _ensure_init() -> None:
        """Bootstrap the in-DuckDB tables on first use."""
        global _initialized
        with _lock:
            if _initialized:
                return
            con = _connect()
            csv_path = _cleaned_csv_path()
            # Tickets view — single source of truth for the demo.
            con.execute(
                f"""
                CREATE OR REPLACE TABLE tickets AS
                SELECT
                    ticket_id,
                    CAST(date AS DATE) AS date,
                    product_sku,
                    product_name,
                    product_category,
                    component,
                    region,
                    city,
                    severity,
                    description,
                    source,
                    customer_id,
                    CAST(purchase_date AS DATE) AS purchase_date,
                    age_months,
                    days_to_resolve,
                    resolution,
                    is_repeat,
                    is_anomaly_pattern
                FROM read_csv_auto('{csv_path}', header=true)
                """
            )
            # Action ledger lives in the same DuckDB file (see src/ledger).
            _initialized = True
            con.close()

    # ── Core queries ─────────────────────────────────────────────────────

    def ticket(self, ticket_id: str) -> dict[str, Any] | None:
        row = self._con.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", [ticket_id]
        ).fetchone()
        if not row:
            return None
        cols = [d[0] for d in self._con.description]
        return dict(zip(cols, row, strict=False))

    def tickets_by_ids(self, ids: list[str]) -> list[dict[str, Any]]:
        if not ids:
            return []
        placeholders = ",".join(["?"] * len(ids))
        rows = self._con.execute(
            f"SELECT * FROM tickets WHERE ticket_id IN ({placeholders})",
            ids,
        ).fetchall()
        cols = [d[0] for d in self._con.description]
        return [dict(zip(cols, r, strict=False)) for r in rows]

    def products(self) -> list[dict[str, Any]]:
        rows = self._con.execute(
            """
            SELECT product_sku,
                   ANY_VALUE(product_name) AS product_name,
                   ANY_VALUE(product_category) AS product_category,
                   COUNT(*) AS ticket_count
            FROM tickets
            GROUP BY product_sku
            ORDER BY ticket_count DESC
            """
        ).fetchall()
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]

    def components_for_product(self, product_sku: str) -> list[dict[str, Any]]:
        rows = self._con.execute(
            """
            SELECT component, COUNT(*) AS ticket_count
            FROM tickets
            WHERE product_sku = ?
            GROUP BY component
            ORDER BY ticket_count DESC
            """,
            [product_sku],
        ).fetchall()
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]

    def cluster_browser(
        self,
        *,
        product_sku: str | None = None,
        region: str | None = None,
        severity: str | None = None,
        since: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Group tickets by (product, component, batch-ish). Deterministic, no ML.

        The grouping is the same shape DBSCAN would produce on
        `description_vector` later, so the dashboard contract does not
        change when ML lands.
        """
        clauses = []
        params: list[Any] = []
        if product_sku:
            clauses.append("product_sku = ?")
            params.append(product_sku)
        if region:
            clauses.append("region = ?")
            params.append(region)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if since:
            clauses.append("date >= CAST(? AS DATE)")
            params.append(since)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = f"""
            SELECT
                product_sku,
                ANY_VALUE(product_name) AS product_name,
                component,
                region,
                severity,
                COUNT(*) AS ticket_count,
                COUNT(DISTINCT customer_id) AS customer_count,
                MAX(date) AS last_seen,
                MIN(date) AS first_seen
            FROM tickets
            {where}
            GROUP BY product_sku, component, region, severity
            ORDER BY ticket_count DESC
            LIMIT ?
        """
        params.append(limit)
        rows = self._con.execute(sql, params).fetchall()
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]

    def similar_tickets(
        self,
        *,
        product_sku: str,
        component: str,
        symptom_keyword: str | None = None,
        exclude_ticket_id: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Find the most-similar resolved tickets.

        Similarity is rule-based in v2: same (product, component) and
        a lexical overlap on the description (if a keyword is provided),
        ranked by recency. v2.1 swaps the lexical score for cosine
        similarity over `description_vector`.
        """
        if symptom_keyword:
            # Use the cleaned-text column if present, else lowercase description.
            rows = self._con.execute(
                """
                SELECT ticket_id, product_sku, product_name, component, severity,
                       description, resolution, days_to_resolve, date
                FROM tickets
                WHERE product_sku = ?
                  AND component = ?
                  AND (? IS NULL OR LOWER(description) LIKE '%' || LOWER(?) || '%')
                  AND (? IS NULL OR ticket_id != ?)
                  AND resolution IS NOT NULL
                ORDER BY date DESC
                LIMIT ?
                """,
                [
                    product_sku,
                    component,
                    symptom_keyword,
                    symptom_keyword,
                    exclude_ticket_id,
                    exclude_ticket_id,
                    limit,
                ],
            ).fetchall()
        else:
            rows = self._con.execute(
                """
                SELECT ticket_id, product_sku, product_name, component, severity,
                       description, resolution, days_to_resolve, date
                FROM tickets
                WHERE product_sku = ?
                  AND component = ?
                  AND (? IS NULL OR ticket_id != ?)
                  AND resolution IS NOT NULL
                ORDER BY date DESC
                LIMIT ?
                """,
                [product_sku, component, exclude_ticket_id, exclude_ticket_id, limit],
            ).fetchall()
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]

    def same_batch_alerts(
        self,
        *,
        min_tickets: int = 5,
        limit: int = 20,
        window_days: int = 30,
        baseline_days: int = 365,
        reference_date: str | None = None,
    ) -> list[dict[str, Any]]:
        """The demo-closer query (architecture Appendix B.12).

        Surfaces (product, component) combinations whose ticket count
        has spiked. v2 uses a simple count; v2.1 adds Isolation-Forest
        velocity. The grouping matches the architecture's
        `v_same_batch_alerts` view exactly.

        Parameters
        ----------
        window_days  : days into the past that count as "recent"
        baseline_days: days into the past that count as "baseline"
        reference_date: anchor "today" (for the demo against older data);
                        defaults to CURRENT_DATE.
        """
        anchor = "CAST(? AS DATE)" if reference_date else "CURRENT_DATE"
        # Param order must match the order of `?` in the SQL.
        # 1. The two numerics in `COUNT(*) * 1.0 * ? / ?` (window_days, baseline_days).
        # 2. The anchor dates in each WHERE clause.
        # 3. The HAVING and LIMIT.
        params: list[Any] = [window_days, baseline_days]
        if reference_date:
            params.extend([reference_date, reference_date, reference_date])
        params.extend([min_tickets, limit])
        rows = self._con.execute(
            f"""
            WITH baseline AS (
                SELECT product_sku, component,
                       COUNT(*) * 1.0 * ? / ? AS monthly_baseline
                FROM tickets
                WHERE date < {anchor} - INTERVAL '{int(window_days)} day'
                  AND date >= {anchor} - INTERVAL '{int(baseline_days)} day'
                GROUP BY product_sku, component
            ),
            recent AS (
                SELECT product_sku, component, region, COUNT(*) AS ticket_count
                FROM tickets
                WHERE date >= {anchor} - INTERVAL '{int(window_days)} day'
                GROUP BY product_sku, component, region
            )
            SELECT
                r.product_sku,
                ANY_VALUE(t.product_name) AS product_name,
                r.component,
                r.region,
                r.ticket_count,
                ROUND(COALESCE(b.monthly_baseline, 1), 1) AS monthly_baseline,
                CASE
                    WHEN COALESCE(b.monthly_baseline, 0) = 0 THEN NULL
                    ELSE ROUND(r.ticket_count / b.monthly_baseline, 1)
                END AS spike_ratio
            FROM recent r
            JOIN tickets t
              ON t.product_sku = r.product_sku AND t.component = r.component
            LEFT JOIN baseline b
              ON b.product_sku = r.product_sku AND b.component = r.component
            GROUP BY r.product_sku, r.component, r.region, r.ticket_count, b.monthly_baseline
            HAVING r.ticket_count >= ?
            ORDER BY r.ticket_count DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]
        return [
            dict(zip([d[0] for d in self._con.description], r, strict=False))
            for r in rows
        ]

    def ticket_stats(self) -> dict[str, Any]:
        row = self._con.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE severity = 'Critical') AS critical,
                COUNT(*) FILTER (WHERE severity = 'Medium') AS medium,
                COUNT(*) FILTER (WHERE severity = 'Low') AS low,
                COUNT(*) FILTER (WHERE is_repeat) AS repeats,
                COUNT(*) FILTER (WHERE is_anomaly_pattern) AS anomalies
            FROM tickets
            """
        ).fetchone()
        cols = [d[0] for d in self._con.description]
        return dict(zip(cols, row, strict=False))

    # Convenience: load a sample of tickets as DataFrame (for EDA / debug).
    def sample(self, n: int = 100) -> pd.DataFrame:
        return self._con.execute(
            "SELECT * FROM tickets ORDER BY date DESC LIMIT ?", [n]
        ).df()
