"""Focused tests for the trust-critical Qubot behaviors (v3)."""
import pytest

from src.qubot.agent import answer
from src.ai.grounding import verify_citations
from src.qubot.retrievers import run_retriever, data_as_of
from src.qubot.schemas import Filters


# ── SQL safety (§5.4) ──────────────────────────────────────────────────────

@pytest.mark.parametrize("evil", [
    "component; DROP TABLE complaints", "1=1", "make--", "(SELECT 1)", "nope",
])
def test_identifier_injection_blocked(evil):
    with pytest.raises(ValueError):
        run_retriever("sql_aggregate", {"filters": Filters().model_dump(), "group_by": [evil]})


def test_value_injection_is_a_literal():
    ev, _, _ = run_retriever(
        "sql_aggregate",
        {"filters": Filters(make="'; DROP TABLE complaints; --").model_dump()})
    assert ev.rows == [] or all("complaint_count" in r for r in ev.rows)


def test_limit_capped():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        run_retriever("sql_aggregate", {"filters": Filters().model_dump(), "limit": 9999})


# ── grounding (§1.2) ───────────────────────────────────────────────────────

def test_grounding_catches_invented_ids():
    report = {"answer": "see 12345678 and 99999999", "citations": [{"id": "99999999"}]}
    assert verify_citations(report, {"12345678"}) == ["99999999"]


# ── lifecycle behaviors ────────────────────────────────────────────────────

def test_refusal_pii_is_structured():
    a = answer("who filed ODI 11742988", surface="cli")
    assert a.refused and a.reason_code == "pii" and a.suggestions


def test_on_empty_abort_is_honest_not_crash():
    # No Bolt EV steering recall in the backtest -> abort -> honest structured answer.
    a = answer("why did steering spike before the Bolt EV recall", surface="cli")
    assert not a.refused and a.reason_code == "no_data" and a.suggestions
    assert any(s.on_empty_action == "aborted" for s in a.plan.steps)


def test_fast_path_skips_llm_zero_cost():
    a = answer("how many steering complaints for the Civic this month", surface="cli")
    assert a.plan.route_kind == "fast" and a.plan.llm_calls == 0 and a.cost_usd == 0.0


def test_data_as_of_stamped_on_every_answer():
    for q in ["how many brake complaints for the Bolt EV", "who filed ODI 1"]:
        assert answer(q, surface="cli").data_as_of == data_as_of()


def test_surface_parity():
    q = "what is our median lead time on recalls we caught"
    assert answer(q, surface="cli").plan.route_id == answer(q, surface="api").plan.route_id


def test_clarify_on_ambiguous_make():
    a = answer("how are Hyundai brakes doing", surface="cli")
    assert a.plan.policy_decision == "clarify" and a.reason_code == "missing_entity"
    assert "model" in a.answer.lower()


def test_deep_answer_carries_full_plan():
    a = answer("what is our median lead time on recalls we caught", surface="cli")
    p = a.plan
    assert p.route_id == "lead_time_scoreboard" and p.context_version and p.context_resources
    assert p.steps and not a.refused
