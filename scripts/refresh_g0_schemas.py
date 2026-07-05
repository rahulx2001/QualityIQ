"""Refresh context/schemas/*.md with verbatim DuckDB DESCRIBE + row counts (G0 §2).

Run after `make qubot-db` and `make qubot-fixture`:
    python scripts/refresh_g0_schemas.py
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "context" / "schemas"
PROD_DB = os.getenv("QUBOT_DB", "data/nhtsa.duckdb")
FIXTURE_DB = "eval/qubot/fixtures/eval.duckdb"

TABLES = [
    "complaints",
    "recalls",
    "weekly_anomalies",
    "clusters",
    "cluster_assignments",
    "backtest_results",
]

META: dict[str, dict[str, str]] = {
    "complaints": {
        "title": "complaints",
        "grain": "One row per NHTSA consumer complaint.",
        "primary_key": "odi_number",
        "date_column": "date_received",
        "notes": (
            "`component` is the primary (first-listed) NHTSA component; `components_raw` keeps "
            "the full comma-joined list. Citable id: `odi_number`."
        ),
    },
    "recalls": {
        "title": "recalls",
        "grain": "One row per NHTSA recall campaign.",
        "primary_key": "recall_id",
        "date_column": "recall_date",
        "notes": "Citable id: `recall_id` (NHTSA campaign number, e.g. 23V456000).",
    },
    "weekly_anomalies": {
        "title": "weekly_anomalies",
        "grain": "One row per (make, model, component, week).",
        "primary_key": "(make, model, component, week)",
        "date_column": "week",
        "notes": "Phase-3 rolling z-score spikes. `z_score >= 3` marks a spike.",
    },
    "clusters": {
        "title": "clusters",
        "grain": "One row per cluster_id.",
        "primary_key": "cluster_id",
        "date_column": "_(none — static cluster catalog)_",
        "notes": "",
    },
    "cluster_assignments": {
        "title": "cluster_assignments",
        "grain": "One row per odi_number.",
        "primary_key": "odi_number",
        "date_column": "_(none — assignment snapshot)_",
        "notes": "",
    },
    "backtest_results": {
        "title": "backtest_results",
        "grain": "One row per recall campaign evaluated by the early-warning backtest.",
        "primary_key": "recall_id",
        "date_column": "recall_date",
        "notes": (
            "Phase-7 replay. `caught=true` means a qualifying anomaly (z>=3) fired STRICTLY "
            "before recall_date within 365d. `lead_days = recall_date - alert_date`."
        ),
    },
}


def _describe_block(con, table: str) -> str:
    rows = con.execute(f"DESCRIBE {table}").fetchall()
    lines = ["column_name\tcolumn_type\tnull\tkey\tdefault\textra"]
    for col, typ, null, key, default, extra in rows:
        lines.append(f"{col}\t{typ}\t{null}\t{key}\t{default}\t{extra}")
    return "\n".join(lines)


def _stats(db_path: str) -> tuple[dict[str, int], str]:
    con = duckdb.connect(db_path, read_only=True)
    try:
        counts = {
            t: int(con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]) for t in TABLES
        }
        dao = con.execute("SELECT max(date_received) FROM complaints").fetchone()[0]
        dao_s = str(dao) if isinstance(dao, date) else str(dao)[:10]
        return counts, dao_s
    finally:
        con.close()


def main() -> int:
    prod_counts, prod_dao = _stats(PROD_DB)
    fix_counts, _ = _stats(FIXTURE_DB)

    con = duckdb.connect(PROD_DB, read_only=True)
    try:
        for table in TABLES:
            meta = META[table]
            describe = _describe_block(con, table)
            body = f"""# `{meta['title']}`

{meta['grain']}

- **grain**: {meta['grain']}
- **primary_key**: {meta['primary_key']}
- **date_column**: {meta['date_column']}
- **row_count** (production warehouse): {prod_counts[table]}
- **row_count** (G0 eval fixture): {fix_counts[table]}
- **data_as_of** (max date_received): {prod_dao}

{meta['notes']}

## DESCRIBE (verbatim terminal output)

```
{describe}
```
"""
            out = SCHEMA_DIR / f"{table}.md"
            out.write_text(body.strip() + "\n", encoding="utf-8")
            print(f"wrote {out.name}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())