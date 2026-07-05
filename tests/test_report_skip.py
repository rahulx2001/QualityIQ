"""Report write suppression during eval (audit F-005)."""
from __future__ import annotations

from datetime import date

from src.qubot.report_writer import write_report
from src.qubot.schemas import Filters, Plan, QubotAnswer


def test_skip_report_env(monkeypatch):
    monkeypatch.setenv("QUBOT_SKIP_REPORT", "1")
    plan = Plan(
        question_norm="test",
        surface="cli",
        policy_decision="proceed",
        filters=Filters(),
    )
    ans = QubotAnswer(answer="ok", plan=plan, data_as_of=date(2026, 6, 10))
    assert write_report(ans, "test question") is None