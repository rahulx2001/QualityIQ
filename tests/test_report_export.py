"""Report bundle/index tests (Feature 3)."""
from __future__ import annotations

from pathlib import Path

from src.qubot.report_export import (
    bundle_reports,
    collect_reports,
    create_report_pr,
    parse_report,
    write_index,
)

SAMPLE = """# Qubot answer

**Question:** what is spiking this month

**Answer:** test

- **data_as_of**: 2026-06-10

## Plan (why it answered that)
- **route**: playbook / `spike_scan`  depth=`fast`
- **context_version**: `abc123def456`
"""


def test_report_parsing(tmp_path):
    p = tmp_path / "20260101-test.md"
    p.write_text(SAMPLE, encoding="utf-8")
    entry = parse_report(p)
    assert entry is not None
    assert entry.question == "what is spiking this month"
    assert entry.route == "spike_scan"
    assert entry.data_as_of == "2026-06-10"
    assert entry.context_version.startswith("abc123")


def test_empty_reports_folder(tmp_path, monkeypatch):
    reports = tmp_path / "reports" / "qubot"
    reports.mkdir(parents=True)
    monkeypatch.setattr("src.qubot.report_export.REPORT_DIR", reports)
    monkeypatch.setattr("src.qubot.report_export.INDEX_PATH", reports / "index.md")
    path = write_index([])
    text = Path(path).read_text(encoding="utf-8")
    assert "No reports yet" in text


def test_report_index_generation(tmp_path, monkeypatch):
    reports = tmp_path / "reports" / "qubot"
    reports.mkdir(parents=True)
    (reports / "20260101-spike.md").write_text(SAMPLE, encoding="utf-8")
    monkeypatch.setattr("src.qubot.report_export.REPORT_DIR", reports)
    monkeypatch.setattr("src.qubot.report_export.INDEX_PATH", reports / "index.md")
    entries = collect_reports()
    assert len(entries) == 1
    path = bundle_reports()
    text = Path(path).read_text(encoding="utf-8")
    assert "spike_scan" in text
    assert "what is spiking" in text


def test_no_auto_commit_without_gh(monkeypatch):
    monkeypatch.setattr("src.qubot.report_export._gh_available", lambda: False)
    assert create_report_pr() == 1


def test_dry_run_prints_commands(monkeypatch, capsys):
    monkeypatch.setattr("src.qubot.report_export._gh_available", lambda: True)
    monkeypatch.setattr("src.qubot.report_export._git_dirty", lambda: False)
    monkeypatch.setattr("src.qubot.report_export.bundle_reports", lambda limit=50, include_eval=False: "/tmp/index.md")
    rc = create_report_pr(dry_run=True)
    out = capsys.readouterr().out
    assert rc == 0
    assert "DRY-RUN" in out
    assert "gh pr create" in out


def test_dry_run_prints_commands_when_dirty(monkeypatch, capsys):
    monkeypatch.setattr("src.qubot.report_export._gh_available", lambda: True)
    monkeypatch.setattr("src.qubot.report_export._git_dirty", lambda: True)
    monkeypatch.setattr("src.qubot.report_export.bundle_reports", lambda limit=50, include_eval=False: "/tmp/index.md")
    rc = create_report_pr(dry_run=True)
    out = capsys.readouterr().out
    assert rc == 0
    assert "dirty" in out.lower()
    assert "DRY-RUN" in out


def test_curated_filter_excludes_unknown_route(tmp_path, monkeypatch):
    reports = tmp_path / "reports" / "qubot"
    reports.mkdir(parents=True)
    good = """# Qubot answer
**Question:** how many Civic complaints
- **route**: fast / `sql_aggregate`
- **context_version**: `abc123def456`
"""
    bad = """# Qubot answer
**Question:** eval probe
- **route**: strategy / `unknown`
- **context_version**: `e3b0c44298fc`
"""
    (reports / "good.md").write_text(good, encoding="utf-8")
    (reports / "bad.md").write_text(bad, encoding="utf-8")
    monkeypatch.setattr("src.qubot.report_export.REPORT_DIR", reports)
    entries = collect_reports(include_eval=False)
    assert len(entries) == 1
    assert entries[0].route == "sql_aggregate"