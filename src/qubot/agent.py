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
from src.qubot.retrievers import data_as_of, run_retriever, staleness_warning
from src.qubot.router import route
from src.qubot.schemas import Evidence, Filters, Plan, QubotAnswer, StepRecord
from src.security import validate_question

Surface = Literal["api", "cli", "digest"]
MAX_LLM_CALLS = 2  # per-question ceiling (§3.2)


# ────────────────────────── strategy param mapping ────────────────────────


def _strategy_params(
    route_id: str, filters: Filters, question: str, *, param_overrides: dict | None = None
) -> dict:
    ov = param_overrides or {}
    if route_id == "sql_aggregate":
        group_by = ov.get("group_by") or (
            ["component"] if not filters.component else ["model"]
        )
        limit = ov.get("limit", 10)
        return {"filters": filters.model_dump(mode="json"), "group_by": group_by, "limit": limit}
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


def _attach_context(plan: Plan, route_id: str) -> str:
    """Step 7 — load versioned context pack after execute, before synthesis (§3)."""
    rid = route_id if route_id in ctxmod.CONTEXT_MATRIX else "sql_aggregate"
    resources, ctx_version = ctxmod.load_pack(rid)
    plan.context_resources = ctxmod.resource_refs(resources)
    plan.context_version = ctx_version
    return ctxmod.render_pack(resources)


# ─────────────────────────── deterministic answers ────────────────────────


def _refusal(plan: Plan, reason: str, answer: str, suggestions: list[str]) -> QubotAnswer:
    plan.policy_decision = "refuse"
    plan.reason_code = reason
    _attach_context(plan, "__refusal__")
    return QubotAnswer(answer=answer, plan=plan, refused=True, reason_code=reason,
                       suggestions=suggestions, data_as_of=data_as_of())


def _render_fast(
    question: str, filters: Filters, plan: Plan, *, param_overrides: dict | None = None
) -> QubotAnswer:
    """Skip-LLM trust tier (§8): deterministic rendering straight from SQL. Cost $0."""
    ov = param_overrides or {}
    group_by = ov.get("group_by") or (["model"] if filters.component else ["component"])
    limit = ov.get("limit", 5)
    ev, used, ms = run_retriever(
        "sql_aggregate",
        {"filters": filters.model_dump(mode="json"), "group_by": group_by, "limit": limit},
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


def _collect_citations(evidence: list[Evidence]):
    """Dedup DB-sourced citable IDs into Citations (grounded by construction)."""
    import re

    from src.qubot.schemas import Citation
    seen: set[str] = set()
    out: list = []
    for e in evidence:
        for cid in e.citable_ids:
            s = str(cid)
            if s in seen:
                continue
            seen.add(s)
            kind = "recall" if re.match(r"\d{2}[VESTC]\d{6}", s) else "odi"
            out.append(Citation(id=s, kind=kind))
    return out[:10]


def _render_playbook_table(question: str, plan: Plan,
                           evidence: list[Evidence]) -> QubotAnswer:
    """Skip-LLM table synthesis (§7.2, §8) for playbooks with depth=fast or synthesis=table."""
    lines: list[str] = []
    for e in evidence:
        if not e.rows:
            continue
        if e.retriever == "backtest_proof":
            summ = next((r for r in e.rows if r.get("kind") == "summary"), None)
            if summ:
                lines.append(
                    f"Median lead time on recalls we caught: {summ['median_lead_days']} days "
                    f"across {summ['caught_count']} recalls "
                    f"(range {summ['min_lead_days']}–{summ['max_lead_days']} days).")
            for r in e.rows:
                if r.get("kind") == "summary" or not r.get("recall_id"):
                    continue
                caught = "caught" if r.get("caught") else "missed"
                lines.append(
                    f"- {r.get('make', '')} {r.get('model', '')} {r.get('component', '')} · "
                    f"recall {r['recall_id']} · lead {r.get('lead_days')}d ({caught}).".strip())
        elif e.retriever == "spikes_in_window":
            for r in e.rows:
                lines.append(
                    f"- {r.get('make', '')} {r.get('model', '')} {r.get('component', '')}: "
                    f"{r.get('complaint_count')} complaints, z={r.get('z_score')} "
                    f"(week of {r.get('week')}).".strip())
        elif e.retriever == "cluster_themes":
            for r in e.rows:
                lines.append(f"- {r.get('theme_label')}: {r.get('complaint_count')} complaints.")
        elif e.retriever == "sql_aggregate":
            for r in e.rows:
                label = r.get("model") or r.get("component") or ""
                lines.append(f"- {label}: {r.get('complaint_count')} complaints.")
        else:
            for r in e.rows:
                lines.append("- " + ", ".join(f"{k}={v}" for k, v in r.items()))

    body = "\n".join(lines) if lines else "No matching rows in the recent window."
    answer = f"{body}\nData as of {data_as_of()}."
    return QubotAnswer(answer=answer, citations=_collect_citations(evidence),
                       evidence=evidence, plan=plan, cost_usd=0.0, data_as_of=data_as_of())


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


def _run_comparison(plan: Plan, filters: Filters, years: list[int]) -> list[Evidence]:
    """Comparison mode (§7.6): sql_aggregate twice, then SQL-computed delta via registry."""
    from datetime import date

    y1, y2 = years
    evs: list[Evidence] = []

    for y in (y1, y2):
        f = filters.model_copy(update={"date_from": date(y, 1, 1), "date_to": date(y, 12, 31)})
        raw = {"filters": f.model_dump(mode="json"), "total_only": True}
        ev, used, ms = run_retriever("sql_aggregate", raw)
        evs.append(ev)
        plan.steps.append(StepRecord(
            step_id=f"comparison_{y}", retriever="sql_aggregate", params=used,
            row_count=len(ev.rows), elapsed_ms=ms,
        ))

    delta_raw = {
        "filters": filters.model_dump(mode="json"),
        "year_a": y1,
        "year_b": y2,
    }
    ev_delta, used_delta, ms_delta = run_retriever("comparison_delta", delta_raw)
    evs.append(ev_delta)
    plan.steps.append(StepRecord(
        step_id="comparison_delta", retriever="comparison_delta", params=used_delta,
        row_count=len(ev_delta.rows), elapsed_ms=ms_delta,
    ))
    return evs


# ─────────────────────────────── entry point ──────────────────────────────


def answer(
    question: str,
    *,
    surface: Surface,
    filters_override: Filters | None = None,
    param_overrides: dict | None = None,
    prior_plan: Plan | None = None,
    followup_changes: list[str] | None = None,
    route_lock: tuple[str, str] | None = None,
    policy_question: str | None = None,
    report_question: str | None = None,
) -> QubotAnswer:
    started = time.time()

    # 1. normalize — API validates strictly; CLI/digest truncate on unexpected errors only.
    from fastapi import HTTPException

    try:
        q = validate_question(question)
    except HTTPException:
        raise
    except Exception:
        q = (question or "").strip()[:500]

    # 2. extract (or follow-up override)
    filters = filters_override if filters_override is not None else extract(q)

    plan = Plan(question_norm=q, surface=surface, policy_decision="proceed", filters=filters)
    if prior_plan is not None:
        from src.qubot.followup import plan_id

        plan.parent_plan_id = plan_id(prior_plan)
        if followup_changes:
            plan.followup_changes = list(followup_changes)

    # 3. policy (entity-aware; follow-up may check only the new fragment)
    pol = decide(policy_question or q, filters, surface)
    if pol.decision == "refuse":
        ans = _refusal(plan, pol.reason_code or "out_of_domain",
                       "I can't answer that from NHTSA complaint and recall data.",
                       pol.suggestions)
        return _emit(ans, report_question or q, started)
    if pol.decision == "clarify":
        plan.policy_decision = "clarify"
        plan.reason_code = pol.reason_code
        if surface == "digest":
            # Non-interactive digest auto-skips clarify (v3 §9.2).
            ans = QubotAnswer(
                answer=(
                    f"_Skipped (clarify needed: {pol.reason_code or 'missing_entity'})._ "
                    f"{pol.clarify_question or 'Could you clarify?'}"
                ),
                plan=plan,
                refused=False,
                reason_code=pol.reason_code,
                suggestions=pol.suggestions,
                data_as_of=data_as_of(),
            )
        else:
            ans = QubotAnswer(
                answer=pol.clarify_question or "Could you clarify?",
                plan=plan,
                refused=False,
                reason_code=pol.reason_code,
                suggestions=pol.suggestions,
                data_as_of=data_as_of(),
            )
        return _emit(ans, report_question or q, started)

    # 4. route (follow-up locks parent route — no re-route on concatenated text)
    cmp_years: list[int] = []
    if route_lock is not None and route_lock[0] == "comparison" and prior_plan:
        cmp_years = [int(x) for x in prior_plan.matched_triggers if str(x).isdigit()]
    elif route_lock is None:
        cmp_years = comparison_years(q)

    if route_lock is not None and not cmp_years:
        kind, rid = route_lock
        from src.qubot.router import Route

        depth = prior_plan.depth if prior_plan else ("fast" if kind == "fast" else "deep")
        triggers = list(prior_plan.matched_triggers) if prior_plan else []
        r = Route(kind=kind, route_id=rid, matched_triggers=triggers, depth=depth)
    elif not cmp_years:
        r = route(q, filters)
    else:
        r = None  # comparison branch below

    emit_q = report_question or q

    if cmp_years:
        plan.route_kind = "comparison"
        plan.route_id = "comparison"
        plan.matched_triggers = [str(y) for y in cmp_years]
        plan.depth = "deep"
    elif r is not None:
        plan.route_kind = r.kind
        plan.route_id = r.route_id
        plan.matched_triggers = r.matched_triggers
        plan.depth = r.depth
        if r.kind == "strategy" and r.route_id == "sql_aggregate" and not r.matched_triggers:
            plan.policy_decision = "fallback"

    # 5/6. execute (context loaded in step 7, after execute)
    if cmp_years:
        evidence = _run_comparison(plan, filters, cmp_years)
        ctx_pack = _attach_context(plan, "comparison")
        return _emit(_deep(q, plan, evidence, ctx_pack), emit_q, started)

    assert r is not None
    if r.kind == "fast":
        ans = _render_fast(q, filters, plan, param_overrides=param_overrides)
        _attach_context(plan, "sql_aggregate")
        ans.plan = plan
        return _emit(ans, emit_q, started)

    if r.kind == "playbook":
        pb = load_playbooks()[r.route_id]
        pb_params = param_overrides or {}
        if pb_params.get("group_by"):
            msg = (
                "Grouping follow-ups aren't supported on playbook routes. "
                "Ask a new question instead."
            )
            plan.policy_decision = "clarify"
            plan.reason_code = "followup_unsupported"
            ans = QubotAnswer(
                answer=msg, plan=plan, refused=False,
                reason_code="followup_unsupported",
                suggestions=[prior_plan.question_norm if prior_plan else q],
                data_as_of=data_as_of(),
            )
            return _emit(ans, emit_q, started)
        evidence, records, abort_reason = execute_playbook(pb, filters)
        plan.steps.extend(records)
        if abort_reason is not None:
            _attach_context(plan, r.route_id)
            return _emit(_honest_abort(plan, evidence, abort_reason, q), emit_q, started)
        if pb.depth == "fast":
            _attach_context(plan, r.route_id)
            return _emit(_render_playbook_table(q, plan, evidence), emit_q, started)
        if pb.synthesis == "table":
            ctx_pack = _attach_context(plan, r.route_id)
            from src.qubot.synthesize import apply_table_gloss

            base = _render_playbook_table(q, plan, evidence)
            return _emit(apply_table_gloss(q, plan, base, ctx_pack), emit_q, started)
        ctx_pack = _attach_context(plan, r.route_id)
        return _emit(_deep(q, plan, evidence, ctx_pack, max_evidence=pb.max_evidence), emit_q, started)

    # strategy
    try:
        ev, used, ms = run_retriever(
            r.route_id, _strategy_params(r.route_id, filters, q, param_overrides=param_overrides)
        )
    except Exception as exc:
        import logging

        logging.getLogger(__name__).exception("retriever %s failed", r.route_id)
        _attach_context(plan, r.route_id)
        msg = "I hit an execution error running that query. Here's what I can look at instead."
        ans = QubotAnswer(
            answer=msg, plan=plan, evidence=[], refused=False,
            reason_code="execution_error", data_as_of=data_as_of(),
            suggestions=["What's spiking recently?", "Median lead time on recalls we caught"],
        )
        return _emit(ans, emit_q, started)
    plan.steps.append(StepRecord(step_id=r.route_id, retriever=r.route_id, params=used,
                                 row_count=len(ev.rows), elapsed_ms=ms))
    if not ev.rows:
        _attach_context(plan, r.route_id)
        return _emit(_honest_abort(plan, [ev], f"no rows from {r.route_id}", q), emit_q, started)
    ctx_pack = _attach_context(plan, r.route_id)
    return _emit(_deep(q, plan, [ev], ctx_pack), emit_q, started)


def _deep(
    q: str, plan: Plan, evidence: list[Evidence], ctx_pack: str, *, max_evidence: int = 50
) -> QubotAnswer:
    from src.qubot.synthesize import synthesize_with_repair
    if plan.llm_calls >= MAX_LLM_CALLS:
        return QubotAnswer(
            answer="This question exceeded the per-question LLM call budget.",
            plan=plan,
            refused=True,
            reason_code="llm_budget_exceeded",
            evidence=evidence,
            data_as_of=data_as_of(),
        )
    return synthesize_with_repair(q, plan, evidence, ctx_pack, max_evidence=max_evidence)


def answer_followup(previous: QubotAnswer, followup: str, *, surface: Surface) -> QubotAnswer:
    """One-step refinement from a prior in-memory answer (CLI/tests)."""
    return answer_followup_from_plan(previous.plan, followup, surface=surface)


def answer_followup_from_plan(prior: Plan, followup: str, *, surface: Surface) -> QubotAnswer:
    """One-step refinement from a server-stored or local Plan."""
    from src.qubot.followup import parse_followup

    started = time.time()
    res = parse_followup(followup, prior)
    from src.qubot.followup import plan_id as compute_plan_id

    if res.kind == "clarify":
        plan = prior.model_copy(deep=True)
        plan.surface = surface
        plan.policy_decision = "clarify"
        plan.reason_code = "followup_clarify"
        plan.parent_plan_id = compute_plan_id(prior)
        plan.followup_changes = ["clarify_requested"]
        ans = QubotAnswer(
            answer=res.message,
            plan=plan,
            refused=False,
            reason_code="followup_clarify",
            suggestions=res.suggestions,
            data_as_of=data_as_of(),
        )
        return _emit(ans, f"{prior.question_norm} [follow-up: {followup.strip()}]", started)
    if res.kind == "unrelated":
        plan = prior.model_copy(deep=True)
        plan.surface = surface
        plan.policy_decision = "refuse"
        plan.reason_code = "followup_unrelated"
        plan.parent_plan_id = compute_plan_id(prior)
        plan.followup_changes = ["unrelated_rejected"]
        ans = QubotAnswer(
            answer=res.message,
            plan=plan,
            refused=True,
            reason_code="followup_unrelated",
            suggestions=res.suggestions,
            data_as_of=data_as_of(),
        )
        return _emit(ans, f"{prior.question_norm} [follow-up: {followup.strip()}]", started)
    if res.kind == "refuse":
        plan = prior.model_copy(deep=True)
        plan.surface = surface
        plan.policy_decision = "refuse"
        plan.reason_code = "followup_refuse"
        plan.parent_plan_id = compute_plan_id(prior)
        plan.followup_changes = ["refuse_requested"]
        ans = QubotAnswer(
            answer=res.message,
            plan=plan,
            refused=True,
            reason_code="followup_refuse",
            suggestions=res.suggestions,
            data_as_of=data_as_of(),
        )
        return _emit(ans, f"{prior.question_norm} [follow-up: {followup.strip()}]", started)
    if res.patch is None:
        plan = prior.model_copy(deep=True)
        plan.surface = surface
        plan.policy_decision = "clarify"
        plan.reason_code = "followup_clarify"
        plan.parent_plan_id = compute_plan_id(prior)
        ans = QubotAnswer(
            answer="Could not apply that follow-up. Please clarify the change.",
            plan=plan,
            refused=False,
            reason_code="followup_clarify",
            data_as_of=data_as_of(),
        )
        return _emit(ans, f"{prior.question_norm} [follow-up: {followup.strip()}]", started)
    synth_q = f"{prior.question_norm} [follow-up: {followup.strip()}]"
    lock = None
    if prior.route_id and prior.route_kind in ("playbook", "strategy", "fast", "comparison"):
        lock = (prior.route_kind, prior.route_id)
    return answer(
        prior.question_norm,
        surface=surface,
        filters_override=res.patch.filters,
        param_overrides=res.patch.param_overrides or None,
        prior_plan=prior,
        followup_changes=res.patch.changes,
        route_lock=lock,
        policy_question=followup.strip(),
        report_question=synth_q,
    )


def _emit(ans: QubotAnswer, question: str, started: float) -> QubotAnswer:
    warn = staleness_warning()
    if warn and ans.answer:
        ans.answer = warn + ans.answer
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