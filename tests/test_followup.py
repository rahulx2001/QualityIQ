"""One-step follow-up tests (Feature 4)."""
from __future__ import annotations

from datetime import date

import pytest

from src.qubot.agent import answer, answer_followup
from src.qubot.followup import parse_followup
from src.qubot.schemas import Filters, Plan


def _plan(**kwargs) -> Plan:
    defaults = dict(
        question_norm="how many steering complaints for the Civic this month",
        surface="cli",
        policy_decision="proceed",
        filters=Filters(component="STEERING", model="Civic", make="Honda"),
        route_kind="fast",
        route_id="sql_aggregate",
    )
    defaults.update(kwargs)
    return Plan(**defaults)


def test_safe_date_followup():
    prior = _plan()
    res = parse_followup("now filter to 2024", prior)
    assert res.kind == "apply"
    assert res.patch.filters.date_from == date(2024, 1, 1)
    assert res.patch.filters.date_to == date(2024, 12, 31)


def test_safe_make_model_followup():
    prior = _plan(filters=Filters(component="STEERING"))
    res = parse_followup("only Honda Civic", prior)
    assert res.kind == "apply"
    assert res.patch.filters.make == "Honda"
    assert res.patch.filters.model == "Civic"


def test_safe_group_by_followup():
    prior = _plan()
    res = parse_followup("break it down by component", prior)
    assert res.kind == "apply"
    assert res.patch.param_overrides.get("group_by") == ["component"]


def test_ambiguous_followup_returns_clarify():
    prior = _plan()
    res = parse_followup("now change the filters", prior)
    assert res.kind == "clarify"


def test_clarify_followup_sets_parent_and_emits():
    base = answer("how many steering complaints for the Civic this month", surface="cli")
    fu = answer_followup(base, "now change the filters", surface="cli")
    assert fu.reason_code == "followup_clarify"
    assert fu.plan.parent_plan_id
    assert fu.plan.followup_changes == ["clarify_requested"]
    assert fu.latency_ms >= 0


def test_unrelated_followup_rejected():
    prior = _plan()
    res = parse_followup("what is the stock price of Tesla", prior)
    assert res.kind == "unrelated"


def test_policy_still_applies_on_followup():
    base = answer("how many steering complaints for the Civic this month", surface="cli")
    fu = answer(
        "who filed ODI 11742988 [follow-up: now filter to 2024]",
        surface="cli",
        filters_override=Filters(),
        prior_plan=base.plan,
        followup_changes=["year=2024"],
    )
    assert fu.refused and fu.reason_code == "pii"


def test_previous_plan_auditable():
    base = answer("how many steering complaints for the Civic this month", surface="cli")
    fu = answer_followup(base, "now filter to 2024", surface="cli")
    assert fu.plan.parent_plan_id
    assert any("year=2024" in c for c in fu.plan.followup_changes)


def test_last_90_days_followup():
    prior = _plan()
    res = parse_followup("make it last 90 days", prior)
    assert res.kind == "apply"
    assert "date_range=last_90_days" in res.patch.changes


def test_followup_preserves_fast_route():
    base = answer("how many steering complaints for the Civic this month", surface="cli")
    assert base.plan.route_kind == "fast"
    fu = answer_followup(base, "break it down by component", surface="cli")
    assert fu.plan.route_kind == "fast"
    assert fu.plan.route_id == "sql_aggregate"
    assert fu.plan.parent_plan_id


def test_followup_does_not_reroute_on_trigger_words():
    """Follow-up text with routing triggers must not change the parent route."""
    base = answer("how many steering complaints for the Civic this month", surface="cli")
    assert base.plan.route_kind == "fast"
    fu = answer_followup(base, "only filter to 2024 what is spiking", surface="cli")
    assert fu.plan.route_kind == "fast"
    assert fu.plan.route_id == "sql_aggregate"