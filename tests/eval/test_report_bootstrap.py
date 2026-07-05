"""report.py must not crash on production-default APP_ENV (audit P1)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_report_live_publish_graceful_without_app_env():
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("APP_ENV", "DASHBOARD_API_KEY", "CLAUDE_API_KEY")
    }
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "eval.qubot.report",
            "--mode",
            "live",
            "--publish",
            "--baseline",
            "eval/qubot/baseline_live.json",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    combined = proc.stdout + proc.stderr
    assert "ValueError" not in combined
    assert "PUBLISH REFUSED" in combined or "MISSING" in combined


def test_publish_offline_refuses_trials_one(tmp_path, monkeypatch):
    from eval.qubot.report import compute_metrics, publish_offline

    bad = {
        "mode": "offline",
        "run_timestamp": "2026-07-05T00:00:00+00:00",
        "trials": 1,
        "n_cases": 1,
        "surface_parity": True,
        "context_version": "abc",
        "records": [
            {
                "route_ok": True,
                "citation_valid": True,
                "answer_ok": True,
                "refuse_ok": None,
                "over_refusal": 0.0,
                "fast": True,
                "tier": "easy",
                "latency_ms": 5,
            }
        ],
    }
    monkeypatch.setattr("eval.qubot.report.DOCS", tmp_path / "qubot_eval.md")
    m = compute_metrics(bad)
    with __import__("pytest").raises(SystemExit, match="trials=1"):
        publish_offline(m, bad, require_gates=False)


def test_publish_fails_on_context_drift(tmp_path, monkeypatch):
    from eval.qubot.report import check_gates, compute_metrics

    result = {
        "mode": "offline",
        "run_timestamp": "2026-07-05T00:00:00+00:00",
        "trials": 3,
        "n_cases": 1,
        "surface_parity": True,
        "context_version": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
        "records": [
            {
                "route_ok": True,
                "citation_valid": True,
                "answer_ok": True,
                "refuse_ok": None,
                "over_refusal": 0.0,
                "fast": True,
                "tier": "easy",
                "latency_ms": 5,
            }
        ],
    }
    m = compute_metrics(result)
    baseline = {"context_version": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "metrics": {}}
    ok, lines = check_gates(m, baseline, strict_publish=True)
    assert not ok
    assert any("context_version drift" in line for line in lines)