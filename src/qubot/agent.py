"""Agent core — the ONLY entry point (v3 §3, §3.1). CLI, API, and digest all call answer().

9-stage lifecycle: normalize -> extract -> policy -> route -> plan -> execute -> context
-> synthesize -> emit. The Plan is built BEFORE execute so even a mid-execution failure
produces an explainable record.

This is a workflow with an LLM narration step, not a reasoning agent (§7.1). Reasoning is in
auditable code; the LLM only narrates numbers the database computed.
"""
from __future__ import annotations

import time
from typing import Literal

from src.qubot import context as ctxmod
from src.qubot.extract import comparison_years, extract
from src.qubot.playbooks import execute_playbook, load_playbooks
from src.qubot.policy import decide
from src.qubot.report_writer import write_report
from src.qubot.retrievers import data_as_of, run_retriever
from src.qubot.router import route
from src.qubot.schemas import Evidence, Filters, Plan, QubotAnswer, StepRecord
from src.security import validate_question

Surface = Literal["api", "cli", "digest"]
MAX_LLM_CALLS = 2  # per-question ceiling (§3.2)


# ────────────────────────── strategy param mapping ────────────────────────


def _strategy_params(route_id: str, filters: Filters, question: str) -> dict:
    if route_id == "sql_aggregate":
        group_by = ["component"] if not filters.component else ["model"]
        return {"filters": filters.model_dump(mode="json"), "group_by": group_by, "limit": 10}
    if route_id == "spikes_in_window":
        return {"make": filters.make, "date_from": filters.date_from,
                "date_to": filters.date_to, "min_zscore": 3.0, "limit": 10}
    if route_id == "similar_complaints":
        return {"anchor_odi": filters.odi_number,
                "anchor_text": None if filters.odi_number else question, "limit": 5}
    if route_id == "cluster_themes":
        return {"filters": filters.model_dump(mode="json"),
                "date_from": filters.date_from, "date_to": filters.date_to, "limit": 5}
    if route_id == "backtest_proof":
        return {"recall_id": filters.recall_id, "component": filters.component,
                "model": filters.model}
    return {"filters": filters.model_dump(mode="json")}


# ─────────────────────────── deterministic answers ────────────────────────


def _refusal(plan: Plan, reason: str, answer: str, suggestions: list[str]) -> QubotAnswer:
    plan.policy_decision = "refuse"
    plan.reason_code = reason
    return QubotAnswer(answer=answer, plan=plan, refused=True, reason_code=reason,
                       suggestions=suggestions, data_as_of=data_as_of())


def _render_fast(question: str, filters: Filters, plan: Plan) -> QubotAnswer:
    """Skip-LLM trust tier (§8): deterministic rendering straight from SQL. Cost $0."""
    group_by = ["model"] if filters.component else ["component"]
    ev, used, ms = run_retriever(
        "sql_aggregate",
        {"filters": filters.model_dump(mode="json"), "group_by": group_by, "limit": 5},
    )
    plan.steps.append(StepRecord(step_id="fast_agg", retriever="sql_aggregate",
                                 params=used, row_count=len(ev.rows), elapsed_ms=ms))
    if not ev.rows:
        return QubotAnswer(
            answer="No matching complaints in the recent window.", plan=plan,
            evidence=[ev], data_as_of=data_as_of())
    top = ev.rows[0]
    total = sum(r["complaint_count"] for r in ev.rows)
    label = filters.component or top.get("component", "")
    window = "recent window"
    if filters.date_from and filters.date_to:
        window = f"{filters.date_from} to {filters.date_to}"
    noun = "complaint" if total == 1 else "complaints"
    lead = f"{total} {label} {noun} ({window})".strip()
    if "model" in top:
        lead += f". Top model: {top['model']} ({top['complaint_count']})"
    lead += f". Data as of {data_as_of()}."
    from src.qubot.schemas import Citation
    cites = [Citation(id=str(i), kind="odi") for i in ev.citable_ids[:5]]
    return QubotAnswer(answer=lead, citations=cites, evidence=[ev], plan=plan,
                       cost_usd=0.0, data_as_of=data_as_of())


def _honest_abort(plan: Plan, evidence: list[Evidence], reason: str,
                  question: str) -> QubotAnswer:
    """on_empty: abort -> an honest structured answer, never a KeyError (§7.2)."""
    msg = ("I don't have data to answer that as asked "
           f"({reason}). Here's what I can look at instead.")
    return QubotAnswer(answer=msg, plan=plan, evidence=evidence, refused=False,
                       reason_code="no_data", data_as_of=data_as_of(),
                       suggestions=["What's spiking recently?",
                                    "Median lead time on recalls we caught",
                                    "Complaint counts by component"])


def _run_comparison(question: str, filters: Filters, years: list[int]) -> list[Evidence]:
    """Comparison mode (§7.6): sql_aggregate twice; the DB computes the deltas."""
    from datetime import date
    from src.qubot.retrievers import _complaint_where, _conn
    y1, y2 = years
    evs: list[Evidence] = []
    counts = {}
    con = _conn()
    try:
        for y in (y1, y2):
            f = filters.model_copy(update={"date_from": date(y, 1, 1), "date_to": date(y, 12, 31)})
            where, params = _complaint_where(f)
            n = con.execute(f"SELECT count(*) FROM complaints WHERE {where}", params).fetchone()[0]
            counts[y] = n
            sample = [str(r[0]) for r in con.execute(
                f"SELECT odi_number FROM complaints WHERE {where} ORDER BY date_received DESC LIMIT 5",
                params).fetchall()]
            evs.append(Evidence(retriever="sql_aggregate", rows=[{"year": y, "complaint_count": n}],
                                citable_ids=sample, sql="comparison count"))
        delta = counts[y2] - counts[y1]
        pct = round(100.0 * delta / counts[y1], 1) if counts[y1] else None
        evs.append(Evidence(retriever="comparison_delta",
                            rows=[{"period_a": y1, "count_a": counts[y1], "period_b": y2,
                                   "count_b": counts[y2], "delta_absolute": delta,
                                   "delta_percent": pct}], citable_ids=[], sql="delta"))
    finally:
        con.close()
    return evs


# ─────────────────────────────── entry point ──────────────────────────────


def answer(question: str, *, surface: Surface) -> QubotAnswer:
    started = time.time()

    # 1. normalize
    try:
        q = validate_question(question)
    except Exception:
        q = (question or "").strip()[:500]

    # 2. extract
    filters = extract(q)

    plan = Plan(question_norm=q, surface=surface, policy_decision="proceed", filters=filters)

    # 3. policy (entity-aware)
    pol = decide(q, filters, surface)
    if pol.decision == "refuse":
        ans = _refusal(plan, pol.reason_code or "out_of_domain",
                       "I can't answer that from NHTSA complaint and recall data.",
                       pol.suggestions)
        return _emit(ans, q, started)
    if pol.decision == "clarify":
        plan.policy_decision = "clarify"
        plan.reason_code = pol.reason_code
        ans = QubotAnswer(answer=pol.clarify_question or "Could you clarify?", plan=plan,
                          refused=False, reason_code=pol.reason_code,
                          suggestions=pol.suggestions, data_as_of=data_as_of())
        return _emit(ans, q, started)

    # 4. route (comparison overrides)
    cmp_years = comparison_years(q)
    r = route(q, filters)
    plan.route_kind = r.kind
    plan.route_id = r.route_id
    plan.matched_triggers = r.matched_triggers
    plan.depth = r.depth

    # 7. context (route-filtered, versioned, token-capped) — assembled next to synthesis
    resources, ctx_version = ctxmod.load_pack(r.route_id if r.route_id in ctxmod.CONTEXT_MATRIX
                                              else "sql_aggregate")
    plan.context_resources = ctxmod.resource_refs(resources)
    plan.context_version = ctx_version
    ctx_pack = ctxmod.render_pack(resources)

    # 5/6. execute
    if cmp_years:
        evidence = _run_comparison(q, filters, cmp_years)
        return _emit(_deep(q, plan, evidence, ctx_pack), q, started)

    if r.kind == "fast":
        return _emit(_render_fast(q, filters, plan), q, started)

    if r.kind == "playbook":
        pb = load_playbooks()[r.route_id]
        evidence, records, abort_reason = execute_playbook(pb, filters)
        plan.steps.extend(records)
        if abort_reason is not None:
            return _emit(_honest_abort(plan, evidence, abort_reason, q), q, started)
        return _emit(_deep(q, plan, evidence, ctx_pack), q, started)

    # strategy
    ev, used, ms = run_retriever(r.route_id, _strategy_params(r.route_id, filters, q))
    plan.steps.append(StepRecord(step_id=r.route_id, retriever=r.route_id, params=used,
                                 row_count=len(ev.rows), elapsed_ms=ms))
    if not ev.rows:
        return _emit(_honest_abort(plan, [ev], f"no rows from {r.route_id}", q), q, started)
    return _emit(_deep(q, plan, [ev], ctx_pack), q, started)


def _deep(q: str, plan: Plan, evidence: list[Evidence], ctx_pack: str) -> QubotAnswer:
    from src.qubot.synthesize import synthesize_with_repair
    return synthesize_with_repair(q, plan, evidence, ctx_pack)


def _emit(ans: QubotAnswer, question: str, started: float) -> QubotAnswer:
    ans.latency_ms = int((time.time() - started) * 1000)
    try:
        ans.report_path = write_report(ans, question)
    except Exception:
        ans.report_path = None
    try:
        from src.api.metrics import record_answer
        record_answer(ans)
    except Exception:
        pass
    return ans
