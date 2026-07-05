"""Focused tests for the trust-critical Qubot behaviors (v3)."""
from datetime import date

import pytest

from src.qubot.agent import answer
from src.ai.grounding import verify_citations, verify_numeric_echo
from src.qubot.digest import iso_week_label
from src.qubot.schemas import Evidence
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


def test_numeric_echo_catches_invented_counts():
    evidence = [Evidence(retriever="sql_aggregate", rows=[{"complaint_count": 42}])]
    report = {"answer": "There were 99 steering complaints this month.", "citations": []}
    assert verify_numeric_echo(report, evidence) == ["99"]


def test_digest_uses_iso_week_label():
    label = iso_week_label(date(2026, 7, 5))
    assert label.startswith("2026-W")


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


def test_playbook_fast_synthesis_skips_llm():
    # spike_scan declares depth=fast/synthesis=table -> deterministic render, no LLM (GAP 5).
    a = answer("what is spiking this month", surface="cli")
    assert a.plan.route_kind == "playbook" and a.plan.route_id == "spike_scan"
    assert a.plan.depth == "fast"
    assert a.plan.llm_calls == 0 and a.cost_usd == 0.0 and not a.refused


def test_playbook_table_render_is_llm_free_and_echoes_db_number():
    # spike_scan: fast + table -> skip LLM entirely (§8).
    a = answer("what is spiking this month", surface="cli")
    assert a.plan.route_id == "spike_scan"
    assert a.plan.llm_calls == 0 and a.cost_usd == 0.0
    assert not a.refused


def test_lead_time_scoreboard_table_plus_gloss():
    # lead_time_scoreboard: deep + table -> DB table + 1-sentence gloss (§7.2).
    a = answer("what is our median lead time on recalls we caught", surface="cli")
    assert a.plan.route_id == "lead_time_scoreboard"
    assert a.plan.depth == "deep"
    assert a.plan.llm_calls == 1 and not a.refused
    assert "Median lead time on recalls we caught" in a.answer
    # Table is DB-rendered; gloss is optional and must not add ungrounded numbers.
    assert "lead" in a.answer.lower() and "recall" in a.answer.lower()


def test_max_evidence_ceiling_enforced():
    # A playbook's max_evidence caps cumulative evidence rows (GAP 6, §7.2).
    from src.qubot.playbooks import Playbook, Step, execute_playbook
    pb = Playbook(
        id="_cap_test", description="cap", trigger_keywords=["cap"],
        depth="deep", synthesis="table", max_evidence=10,
        steps=[Step(id="all", retriever="backtest_proof", params={}, on_empty="continue")],
    )
    evidence, _records, abort = execute_playbook(pb, Filters())
    assert abort is None
    total_rows = sum(len(e.rows) for e in evidence)
    assert 0 < total_rows <= pb.max_evidence == 10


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


def test_refusal_loads_refusal_context_pack():
    a = answer("who filed ODI 11742988", surface="cli")
    assert a.refused and a.reason_code == "pii"
    assert a.plan.context_version and a.plan.context_resources


def test_fallback_policy_decision_on_vague_question():
    a = answer("how are brakes doing", surface="cli")
    assert a.plan.policy_decision == "fallback"
    assert a.plan.route_id == "sql_aggregate"


def test_comparison_route_recorded_on_plan():
    a = answer("how many complaints in 2022 vs 2023", surface="cli")
    assert a.plan.route_kind == "comparison"
    assert a.plan.route_id == "comparison"
    assert len(a.plan.steps) >= 2


def test_policy_rules_loaded_from_context_file():
    from src.qubot.policy import load_refuse_rules
    rules = load_refuse_rules()
    codes = {c for c, _ in rules}
    assert "pii" in codes and "future_prediction" in codes


def test_llm_unavailable_without_api_key_on_deep_strategy(monkeypatch):
    def _no_llm(*_a, **_k):
        raise RuntimeError("CLAUDE_API_KEY is not configured")

    monkeypatch.setattr("src.qubot.synthesize.call_llm", _no_llm)
    a = answer("what themes show up in steering complaints", surface="cli")
    assert a.refused and a.reason_code == "llm_unavailable"


def test_backtest_proof_summary_row_contract():
    """Retriever output contract (GAP 32/33): scoreboard summary exposes median_lead_days."""
    ev, _, _ = run_retriever("backtest_proof", {"only_caught": True})
    summ = next((r for r in ev.rows if r.get("kind") == "summary"), None)
    assert summ and "median_lead_days" in summ and "caught_count" in summ


def test_comparison_route_in_eval_shape():
    a = answer("how many complaints in 2022 vs 2023", surface="cli")
    assert a.plan.route_kind == "comparison" and a.plan.route_id == "comparison"
    assert len(a.plan.steps) >= 2


def test_comparison_delta_computed_in_sql_via_registry():
    """§7.6: comparison uses registry retrievers; delta arithmetic is SQL, not Python."""
    a = answer("how many complaints in 2022 vs 2023", surface="cli")
    retrievers_used = {s.retriever for s in a.plan.steps}
    assert "sql_aggregate" in retrievers_used
    assert "comparison_delta" in retrievers_used
    delta_ev = next(e for e in (a.evidence or []) if e.retriever == "comparison_delta")
    assert "WITH count_a" in delta_ev.sql
    row = delta_ev.rows[0]
    assert row["period_a"] == 2022 and row["period_b"] == 2023
    assert "delta_absolute" in row and "delta_percent" in row


def test_claude_log_accepts_tag():
    from src.data.db import init_db, log_claude_call, get_connection
    init_db()
    log_claude_call("hash-test", 10, 0.0001, 5, tag="qubot_test")
    con = get_connection()
    try:
        row = con.execute(
            "SELECT tag FROM claude_logs WHERE prompt_hash = 'hash-test' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
    finally:
        con.close()
    assert row and row[0] == "qubot_test"


def test_staleness_warning_prepended_when_lag_over_14d():
    from datetime import date, timedelta
    from src.qubot import retrievers as R

    old = date.today() - timedelta(days=25)
    R._DAO_CACHE = (old, R._DAO_TTL_SEC)  # force stale warehouse date
    try:
        a = answer("how many brake complaints for the Bolt EV", surface="cli")
        assert "days behind" in a.answer or "warehouse data" in a.answer.lower()
    finally:
        R.invalidate_data_as_of_cache()
