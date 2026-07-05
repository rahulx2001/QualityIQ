"""Markdown report per answer (v3 §9.1). The report IS the case-study artifact.

Set ``QUBOT_SKIP_REPORT=1`` to suppress writes (eval harness, bulk CI).

Contains: question, answer, evidence tables, citations as NHTSA links, the FULL Plan
(route, triggers, steps with row counts, context resources with hashes, repair record),
cost, latency, data_as_of, context_version.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

from src.qubot.schemas import QubotAnswer

REPORT_DIR = Path(__file__).resolve().parents[2] / "reports" / "qubot"
# NHTSA public link patterns (PRD OQ2), kept consistent with the dashboard citationHref():
# complaints deep-link by ODI complaint id; recalls by campaign number.
NHTSA_COMPLAINT = "https://www.nhtsa.gov/vehiclecomplaints?complaintId={id}"
NHTSA_RECALL = "https://www.nhtsa.gov/recalls?nhtsaId={id}"


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:50] or "answer"


def _evidence_tables(ans: QubotAnswer) -> str:
    out = []
    for e in ans.evidence:
        if not e.rows:
            continue
        # Column set = union of all row keys (rows may be heterogeneous, e.g. a summary row).
        cols: list[str] = []
        for row in e.rows:
            for k in row:
                if k not in cols:
                    cols.append(k)
        out.append(f"**{e.retriever}** ({len(e.rows)} rows)\n")
        out.append("| " + " | ".join(cols) + " |")
        out.append("|" + "|".join(["---"] * len(cols)) + "|")
        for row in e.rows[:15]:
            out.append("| " + " | ".join(str(row.get(c, "")) for c in cols) + " |")
        out.append("")
    return "\n".join(out) or "_No evidence rows._"


def _citations(ans: QubotAnswer) -> str:
    if not ans.citations:
        return "_None._"
    lines = []
    for c in ans.citations:
        url = (NHTSA_RECALL if c.kind == "recall" else NHTSA_COMPLAINT).format(id=c.id)
        lines.append(f"- [{c.id}]({url}) ({c.kind})")
    return "\n".join(lines)


def _plan_block(ans: QubotAnswer) -> str:
    p = ans.plan
    lines = [
        f"- **policy_decision**: {p.policy_decision}"
        + (f" (reason: {p.reason_code})" if p.reason_code else ""),
        f"- **route**: {p.route_kind} / `{p.route_id}`  depth=`{p.depth}`",
        f"- **matched_triggers**: {p.matched_triggers}",
        f"- **filters**: {p.filters.model_dump(exclude_none=True, exclude_defaults=True)}",
        f"- **llm_calls**: {p.llm_calls}",
        f"- **context_version**: `{p.context_version[:12]}`",
        f"- **context_resources**: {p.context_resources}",
    ]
    if p.parent_plan_id:
        lines.append(f"- **parent_plan_id**: `{p.parent_plan_id}`")
    if p.followup_changes:
        lines.append(f"- **followup_changes**: {p.followup_changes}")
    if p.steps:
        lines.append("- **steps**:")
        for s in p.steps:
            lines.append(
                f"    - `{s.step_id}` -> {s.retriever}: rows={s.row_count} "
                f"({s.elapsed_ms}ms) on_empty={s.on_empty_action}"
            )
    if p.repair:
        lines.append(
            f"- **repair**: invalid={p.repair.invalid_ids} "
            f"from={p.repair.source_retrievers} succeeded={p.repair.succeeded}"
        )
    return "\n".join(lines)


def write_report(ans: QubotAnswer, question: str, now: datetime | None = None) -> str | None:
    if os.getenv("QUBOT_SKIP_REPORT", "").strip().lower() in ("1", "true", "yes"):
        return None
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    fname = f"{now:%Y%m%d-%H%M%S%f}_{_slug(question)}.md"
    path = REPORT_DIR / fname
    body = f"""# Qubot answer

**Question:** {question}

**Answer:** {ans.answer}

**Refused:** {ans.refused}{f" (reason: {ans.reason_code})" if ans.refused else ""}

- **cost_usd**: {ans.cost_usd}
- **latency_ms**: {ans.latency_ms}
- **cache_hit**: {ans.cache_hit}
- **data_as_of**: {ans.data_as_of}

## Citations
{_citations(ans)}

## Evidence
{_evidence_tables(ans)}

## Plan (why it answered that)
{_plan_block(ans)}

## Suggestions
{chr(10).join(f"- {s}" for s in ans.suggestions) if ans.suggestions else "_None._"}
"""
    path.write_text(body, encoding="utf-8")
    return str(path)
