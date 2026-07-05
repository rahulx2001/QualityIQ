"""Context lint contract tests (Feature 2)."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.qubot.context import CONTEXT_DIR
from src.qubot.context_lint import lint_context

PROJECT = Path(__file__).resolve().parents[1]


def test_context_lint_passes_current_repo(monkeypatch):
    monkeypatch.setenv("QUBOT_DB", str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb"))
    assert lint_context() == []


def test_missing_required_context_file(monkeypatch, tmp_path):
    monkeypatch.setenv("QUBOT_DB", str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb"))
    missing = tmp_path / "context"
    (missing / "schemas").mkdir(parents=True)
    (missing / "routing").mkdir()
    (missing / "semantics").mkdir()
    (missing / "schemas" / "complaints.md").write_text(
        "# complaints\ngrain\nprimary_key\ndate_column\n", encoding="utf-8"
    )
    monkeypatch.setattr("src.qubot.context_lint.CONTEXT_DIR", missing)
    monkeypatch.setattr("src.qubot.context_lint.SCHEMA_DIR", missing / "schemas")
    violations = lint_context()
    assert any("missing required file" in v for v in violations)


def test_malformed_context_file(monkeypatch, tmp_path):
    monkeypatch.setenv("QUBOT_DB", str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb"))
    ctx = tmp_path / "context"
    for sub in ("schemas", "routing", "semantics"):
        (ctx / sub).mkdir(parents=True)
    (ctx / "semantics" / "metric_definitions.md").write_text("not a formula line\n", encoding="utf-8")
    monkeypatch.setattr("src.qubot.context_lint.CONTEXT_DIR", ctx)
    monkeypatch.setattr("src.qubot.context_lint.SCHEMA_DIR", ctx / "schemas")
    violations = lint_context()
    assert any("[metric]" in v for v in violations)


def test_route_references_missing_context_file(monkeypatch):
    monkeypatch.setenv("QUBOT_DB", str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb"))
    from src.qubot import context as ctxmod

    original = dict(ctxmod.CONTEXT_MATRIX)
    try:
        ctxmod.CONTEXT_MATRIX["sql_aggregate"] = ["routing/does_not_exist.md"]
        violations = lint_context()
        assert any("does_not_exist.md" in v for v in violations)
    finally:
        ctxmod.CONTEXT_MATRIX.clear()
        ctxmod.CONTEXT_MATRIX.update(original)


def test_empty_context_file_flagged(monkeypatch, tmp_path):
    monkeypatch.setenv("QUBOT_DB", str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb"))
    ctx = tmp_path / "context"
    for sub in ("schemas", "routing", "semantics"):
        (ctx / sub).mkdir(parents=True)
    (ctx / "routing" / "entities.md").write_text("   \n", encoding="utf-8")
    monkeypatch.setattr("src.qubot.context_lint.CONTEXT_DIR", ctx)
    violations = lint_context()
    assert any("empty context file" in v for v in violations)


def test_templates_exist():
    templates = PROJECT / "context" / "templates"
    assert (templates / "schema_context_template.md").exists()
    assert (templates / "routing_context_template.md").exists()
    assert (templates / "semantic_context_template.md").exists()