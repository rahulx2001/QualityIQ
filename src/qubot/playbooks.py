"""Playbooks — executable spec: bind resolver + on_empty semantics (v3 §7.2).

A playbook is a pre-authored investigation path. The executor runs its steps in order,
resolving dynamic params from earlier steps via the `bind:` DSL, and honoring on_empty
(abort / skip / continue). Reasoning lives here in auditable code, not in the LLM.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from src.qubot.retrievers import run_retriever
from src.qubot.schemas import Evidence, Filters, StepRecord

PLAYBOOK_DIR = Path(__file__).resolve().parent / "playbooks"
MAX_STEPS = 5  # per-question retriever-step ceiling (§3.2)


class Bind(BaseModel):
    """Explicit data flow: <step_id>.rows[<row>].<field> plus an optional day offset."""

    from_step: str
    field: str
    row: int = 0
    offset_days: int = 0


class Step(BaseModel):
    id: str
    retriever: str
    params: dict = Field(default_factory=dict)
    bind: dict[str, Bind] = Field(default_factory=dict)
    params_from_question: list[str] = Field(default_factory=list)
    on_empty: Literal["abort", "skip", "continue"] = "abort"


class Playbook(BaseModel):
    id: str
    description: str
    trigger_keywords: list[str]
    required_entities: list[str] = Field(default_factory=list)
    depth: Literal["fast", "deep"]
    steps: list[Step]
    synthesis: Literal["narrative", "table", "comparison"]
    max_evidence: int = Field(25, le=50)


@lru_cache(maxsize=1)
def load_playbooks() -> dict[str, Playbook]:
    out: dict[str, Playbook] = {}
    for y in sorted(PLAYBOOK_DIR.glob("*.yaml")):
        data = yaml.safe_load(y.read_text(encoding="utf-8"))
        pb = Playbook(**data)
        out[pb.id] = pb
    return out


# ─────────────────────────────── bind resolver ────────────────────────────


def _set_nested(d: dict, dotted: str, value) -> None:
    """'filters.component' -> d['filters']['component'] = value."""
    parts = dotted.split(".")
    cur = d
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def _resolve_binds(step: Step, results: dict[str, Evidence]) -> tuple[dict, bool]:
    """Return (params, ok). ok=False means a bind source was empty/missing."""
    params = _deep_copy(step.params)
    for target, b in step.bind.items():
        src = results.get(b.from_step)
        if src is None or b.row >= len(src.rows):
            return params, False
        val = src.rows[b.row].get(b.field)
        if val is None:
            return params, False
        if b.offset_days and isinstance(val, (date,)):
            val = val + timedelta(days=b.offset_days)
        elif b.offset_days and isinstance(val, str):
            try:
                val = date.fromisoformat(val[:10]) + timedelta(days=b.offset_days)
            except ValueError:
                pass
        _set_nested(params, target, val)
    return params, True


def _deep_copy(d: dict) -> dict:
    import copy
    return copy.deepcopy(d)


def _apply_question_params(step: Step, filters: Filters, params: dict) -> dict:
    """`params_from_question`: pull named entities straight from the extracted Filters."""
    for name in step.params_from_question:
        val = getattr(filters, name, None)
        if val is not None:
            params[name] = val if not isinstance(val, date) else val
    return params


# ─────────────────────────────── the executor ─────────────────────────────


def execute_playbook(
    pb: Playbook, filters: Filters
) -> tuple[list[Evidence], list[StepRecord], str | None]:
    """Run the playbook. Returns (evidence, step_records, abort_reason).

    abort_reason is non-None when an `on_empty: abort` step produced nothing — the agent
    turns it into an honest structured answer rather than a crash.
    """
    results: dict[str, Evidence] = {}
    evidence: list[Evidence] = []
    records: list[StepRecord] = []
    skipped: set[str] = set()

    for step in pb.steps[:MAX_STEPS]:
        # Downstream steps that bind from a skipped step also skip (§7.2 table).
        if any(b.from_step in skipped for b in step.bind.values()):
            records.append(StepRecord(step_id=step.id, retriever=step.retriever,
                                      on_empty_action="skipped"))
            skipped.add(step.id)
            continue

        params, ok = _resolve_binds(step, results)
        params = _apply_question_params(step, filters, params)

        # A retriever that takes `filters` and got none via bind uses the question's filters.
        model_cls = _retriever_param_model(step.retriever)
        if model_cls and "filters" in model_cls.model_fields and "filters" not in params:
            params["filters"] = filters.model_dump(mode="json")

        if not ok and step.on_empty == "skip":
            records.append(StepRecord(step_id=step.id, retriever=step.retriever,
                                      on_empty_action="skipped"))
            skipped.add(step.id)
            continue

        try:
            ev, used_params, ms = run_retriever(step.retriever, params)
        except Exception:
            import logging

            logging.getLogger(__name__).exception(
                "playbook step %s retriever %s failed", step.id, step.retriever
            )
            records.append(StepRecord(
                step_id=step.id, retriever=step.retriever, params=params,
                on_empty_action="aborted",
            ))
            return evidence, records, f"step '{step.id}' ({step.retriever}) failed"
        results[step.id] = ev
        record = StepRecord(step_id=step.id, retriever=step.retriever,
                            params=used_params, row_count=len(ev.rows), elapsed_ms=ms)

        if not ev.rows:
            if step.on_empty == "abort":
                record.on_empty_action = "aborted"
                records.append(record)
                reason = f"no rows from '{step.id}' ({step.retriever})"
                return evidence, records, reason
            elif step.on_empty == "skip":
                record.on_empty_action = "skipped"
                skipped.add(step.id)
                records.append(record)
                continue
            # continue: keep going with whatever we have
        evidence.append(ev)
        records.append(record)

    return _cap_evidence(evidence, pb.max_evidence), records, None


def _cap_evidence(evidence: list[Evidence], max_evidence: int) -> list[Evidence]:
    """Enforce the per-playbook evidence ceiling (§7.2, §3.2): trim cumulative rows across
    all evidence sets to `max_evidence` (<=50). Bind resolution reads the untruncated
    `results` dict, so trimming the emitted evidence never breaks downstream data flow."""
    capped: list[Evidence] = []
    budget = max_evidence
    for e in evidence:
        if budget <= 0:
            break
        if len(e.rows) <= budget:
            capped.append(e)
            budget -= len(e.rows)
        else:
            capped.append(e.model_copy(update={"rows": e.rows[:budget]}))
            budget = 0
    return capped


def _retriever_param_model(name: str):
    from src.qubot.retrievers import RETRIEVERS
    entry = RETRIEVERS.get(name)
    return entry[0] if entry else None
