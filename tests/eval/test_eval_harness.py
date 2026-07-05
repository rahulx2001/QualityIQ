"""Eval harness contract tests (Feature 1)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.qubot.report import compute_metrics, publish, publish_offline
from eval.qubot.run_eval import run, run_context_ablation

EVAL_DIR = Path(__file__).resolve().parents[2] / "eval" / "qubot"
RESULTS = EVAL_DIR / "results"


@pytest.fixture(autouse=True)
def _fixture_db(monkeypatch):
    monkeypatch.setenv("QUBOT_DB", str(EVAL_DIR / "fixtures" / "eval.duckdb"))


def test_context_ablation_does_not_overwrite_offline_latest(tmp_path, monkeypatch):
    monkeypatch.setattr("eval.qubot.run_eval.RESULTS_DIR", tmp_path)
    run("offline", trials=3, write_latest=True)
    latest = json.loads((tmp_path / "offline_latest.json").read_text())
    assert latest["trials"] == 3

    run_context_ablation("offline", trials=1)
    after = json.loads((tmp_path / "offline_latest.json").read_text())
    assert after["trials"] == 3
    assert (tmp_path / "offline_context_ablation.json").exists()


def test_offline_full_run_keeps_trials_three(tmp_path, monkeypatch):
    monkeypatch.setattr("eval.qubot.run_eval.RESULTS_DIR", tmp_path)
    run("offline", trials=3, write_latest=True)
    run_context_ablation("offline", trials=3)
    data = json.loads((tmp_path / "offline_latest.json").read_text())
    assert data["trials"] == 3
    assert data["n_cases"] == 72


def test_live_publish_refuses_offline_mode(tmp_path, monkeypatch):
    offline = {
        "mode": "offline",
        "run_timestamp": "2026-01-01T00:00:00+00:00",
        "trials": 3,
        "n_cases": 1,
        "records": [],
        "context_version": "abc",
        "surface_parity": True,
    }
    monkeypatch.setattr("eval.qubot.report.RESULTS_DIR", tmp_path)
    monkeypatch.setattr("eval.qubot.report.DOCS", tmp_path / "qubot_eval.md")
    (tmp_path / "offline_latest.json").write_text(json.dumps(offline))
    m = compute_metrics(offline)
    with pytest.raises(SystemExit, match="PUBLISH REFUSED"):
        publish(m, offline)


def test_publish_guard_rejects_missing_live_artifacts(monkeypatch, tmp_path):
    monkeypatch.setattr("eval.qubot.report.RESULTS_DIR", tmp_path)
    monkeypatch.setattr("eval.qubot.report.DOCS", tmp_path / "qubot_eval.md")
    monkeypatch.setattr("src.ai.claude_client.PRICING_PLACEHOLDER", False)

    class _Settings:
        llm_provider = "claude"
        claude_api_key = "sk-ant-test-key-for-ci"

        @property
        def llm_configured(self) -> bool:
            return True

    monkeypatch.setattr("eval.qubot.report.settings", _Settings())
    from eval.qubot import report as report_mod

    with pytest.raises(SystemExit, match="live_latest.json"):
        report_mod.validate_live_publish_ready()


def test_metrics_include_refuse_tier():
    result = json.loads((RESULTS / "offline_latest.json").read_text())
    m = compute_metrics(result)
    assert "refuse" in m["_per_tier_routing"]


def test_live_publish_refuses_when_gates_fail(monkeypatch, tmp_path):
    rec = {
        "route_ok": False,
        "citation_valid": True,
        "answer_ok": True,
        "refuse_ok": None,
        "over_refusal": 0.0,
        "fast": False,
        "tier": "easy",
        "latency_ms": 10,
    }
    live = {
        "mode": "live",
        "run_timestamp": "2026-01-01T00:00:00+00:00",
        "trials": 3,
        "n_cases": 1,
        "records": [rec],
        "context_version": "abc",
        "surface_parity": True,
    }
    eval_dir = tmp_path / "eval" / "qubot"
    results = eval_dir / "results"
    results.mkdir(parents=True)
    (results / "live_latest.json").write_text(json.dumps(live))
    (eval_dir / "baseline_live.json").write_text(
        json.dumps({"metrics": {"routing_accuracy": 1.0}})
    )
    monkeypatch.setattr("eval.qubot.report.RESULTS_DIR", results)
    monkeypatch.setattr("eval.qubot.report.EVAL_DIR", eval_dir)
    monkeypatch.setattr("src.ai.claude_client.PRICING_PLACEHOLDER", False)

    class _Settings:
        llm_provider = "claude"
        claude_api_key = "sk-ant-test-key"

        @property
        def llm_configured(self) -> bool:
            return True

    monkeypatch.setattr("eval.qubot.report.settings", _Settings())
    from eval.qubot import report as report_mod

    m = compute_metrics(live)
    with pytest.raises(SystemExit, match="PUBLISH REFUSED"):
        report_mod.publish(
            m,
            live,
            baseline={"metrics": {"routing_accuracy": 1.0}},
            require_gates=True,
        )


def test_offline_publish_writes_doc(tmp_path, monkeypatch):
    result = json.loads((RESULTS / "offline_latest.json").read_text())
    result["trials"] = 3  # gate requires N=3 artifact (§10.4)
    monkeypatch.setattr("eval.qubot.report.DOCS", tmp_path / "qubot_eval.md")
    m = compute_metrics(result)
    baseline = json.loads((EVAL_DIR / "baseline.json").read_text())
    publish_offline(m, result, baseline=baseline, require_gates=True)
    text = (tmp_path / "qubot_eval.md").read_text()
    assert "OFFLINE CI" in text
    assert "refuse" in text or "Ship gates" in text


def test_live_publish_pins_placeholder_baseline(monkeypatch, tmp_path):
    """First live publish must not fail on empty baseline_live.json (audit P2)."""
    live = json.loads((RESULTS / "offline_latest.json").read_text())
    live["mode"] = "live"
    live["run_timestamp"] = "2026-07-05T12:00:00+00:00"
    live["trials"] = 3
    eval_dir = tmp_path / "eval" / "qubot"
    results = eval_dir / "results"
    results.mkdir(parents=True)
    (results / "live_latest.json").write_text(json.dumps(live))
    (results / "live_context_ablation.json").write_text(
        json.dumps(
            {
                "mode": "live",
                "trials": 3,
                "run_timestamp": live["run_timestamp"],
                "on": {"routing_accuracy": 1.0},
                "off": {"routing_accuracy": 1.0},
            }
        )
    )
    (eval_dir / "baseline_live.json").write_text(
        json.dumps({"context_version": "", "metrics": {}, "mode": "live"})
    )
    docs = tmp_path / "docs" / "qubot_eval.md"
    monkeypatch.setattr("eval.qubot.report.RESULTS_DIR", results)
    monkeypatch.setattr("eval.qubot.report.EVAL_DIR", eval_dir)
    monkeypatch.setattr("eval.qubot.report.DOCS", docs)
    monkeypatch.setattr("src.ai.claude_client.PRICING_PLACEHOLDER", False)

    class _Settings:
        llm_provider = "glm"
        nvidia_api_key = "nvapi-test"

        @property
        def llm_configured(self) -> bool:
            return True

    monkeypatch.setattr("eval.qubot.report.settings", _Settings())
    from eval.qubot import report as report_mod

    m = compute_metrics(live)
    report_mod.publish(m, live, baseline=None, require_gates=True)
    pinned = json.loads((eval_dir / "baseline_live.json").read_text())
    assert pinned.get("metrics")
    assert "LIVE" in docs.read_text()


def test_offline_publish_refuses_failed_gates(tmp_path, monkeypatch):
    bad = {
        "mode": "offline",
        "run_timestamp": "2026-01-01T00:00:00+00:00",
        "trials": 3,
        "n_cases": 1,
        "surface_parity": False,
        "context_version": "abc",
        "records": [
            {
                "route_ok": False,
                "citation_valid": True,
                "answer_ok": True,
                "refuse_ok": None,
                "over_refusal": 0.0,
                "fast": False,
                "tier": "easy",
                "latency_ms": 10,
            }
        ],
    }
    monkeypatch.setattr("eval.qubot.report.DOCS", tmp_path / "qubot_eval.md")
    m = compute_metrics(bad)
    with pytest.raises(SystemExit, match="PUBLISH REFUSED"):
        publish_offline(m, bad, require_gates=True)