"""context_lint.py — drift detection + shape checks (v3 §6.4).

The highest-value check is DRIFT: columns declared in context/schemas/*.md must equal
information_schema.columns in the live DuckDB. This converts "context is a first-class
artifact" from slogan to mechanism.

Run:  python -m src.qubot.context_lint   (exit 0 = pass, 1 = violations)
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import duckdb

from src.qubot.context import CONTEXT_DIR, CONTEXT_MATRIX, ROUTE_TABLES

DB_PATH = os.getenv("QUBOT_DB", "data/nhtsa.duckdb")
SCHEMA_DIR = CONTEXT_DIR / "schemas"
TABLES = ["complaints", "recalls", "weekly_anomalies", "clusters",
          "cluster_assignments", "backtest_results"]

_COL_ROW = re.compile(r"^\|\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\|\s*[A-Za-z0-9_ ]+\s*\|\s*$")


def _declared_columns(table: str) -> set[str]:
    text = (SCHEMA_DIR / f"{table}.md").read_text(encoding="utf-8")
    cols: set[str] = set()
    for line in text.splitlines():
        m = _COL_ROW.match(line.strip())
        if m and m.group(1).lower() != "column":
            cols.add(m.group(1))
    return cols


def _live_columns(con, table: str) -> set[str]:
    rows = con.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = ?",
        (table,),
    ).fetchall()
    return {r[0] for r in rows}


def _known_routes() -> set[str]:
    """Route ids the router can produce: retriever strategies + playbook ids + refusal."""
    routes: set[str] = set(CONTEXT_MATRIX.keys())  # includes strategies + playbook + refusal
    try:  # prefer the live registry once D2 exists
        from src.qubot import retrievers

        routes.update(retrievers.RETRIEVERS.keys())
    except Exception:
        pass
    routes.add("__refusal__")
    pb_dir = Path(__file__).resolve().parent / "playbooks"
    if pb_dir.exists():
        for y in pb_dir.glob("*.yaml"):
            routes.add(y.stem)
    return routes


def lint_context() -> list[str]:
    violations: list[str] = []
    con = duckdb.connect(DB_PATH, read_only=True)

    # 1. DRIFT — the check that matters.
    for table in TABLES:
        if not (SCHEMA_DIR / f"{table}.md").exists():
            violations.append(f"[drift] missing schema file: schemas/{table}.md")
            continue
        declared = _declared_columns(table)
        live = _live_columns(con, table)
        if declared != live:
            missing = live - declared
            extra = declared - live
            if missing:
                violations.append(f"[drift] {table}: columns in DB not declared: {sorted(missing)}")
            if extra:
                violations.append(f"[drift] {table}: columns declared but not in DB: {sorted(extra)}")

    # 2. Every schema file has grain / primary_key / date_column sections.
    for table in TABLES:
        p = SCHEMA_DIR / f"{table}.md"
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8").lower()
        for section in ("grain", "primary_key", "date_column"):
            if section not in text:
                violations.append(f"[shape] schemas/{table}.md missing '{section}' section")

    # 3. Every example_questions.md route exists in the registry / playbooks.
    known = _known_routes()
    eq = CONTEXT_DIR / "routing" / "example_questions.md"
    if eq.exists():
        for line in eq.read_text(encoding="utf-8").splitlines():
            if "=>" in line and line.strip().startswith("-"):
                route = line.split("=>")[-1].strip()
                if route not in known:
                    violations.append(f"[route] example_questions.md references unknown route: {route!r}")

    # 4. Every metric_definitions.md line is formula-shaped (`<name> = <expr>`).
    md = CONTEXT_DIR / "semantics" / "metric_definitions.md"
    if md.exists():
        for line in md.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith(("#", ">", "<", "-", "|")):
                continue
            if "=" not in s or s.split("=")[0].strip() == "":
                violations.append(f"[metric] not formula-shaped: {s!r}")

    # 5. Every file referenced by CONTEXT_MATRIX (and per-route schemas) exists.
    referenced = set()
    for files in CONTEXT_MATRIX.values():
        referenced.update(files)
    for tables in ROUTE_TABLES.values():
        referenced.update(f"schemas/{t}.md" for t in tables)
    for rel in sorted(referenced):
        if not (CONTEXT_DIR / rel).exists():
            violations.append(f"[matrix] referenced file missing: {rel}")

    con.close()
    return violations


def main() -> int:
    violations = lint_context()
    if violations:
        print("CONTEXT LINT FAILED:")
        for v in violations:
            print("  -", v)
        return 1
    print("context lint OK (drift + shape checks pass)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
