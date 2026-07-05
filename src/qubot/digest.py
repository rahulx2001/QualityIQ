"""Weekly proactive digest (v3 §9.2).

Runs a FIXED playbook set through the SAME agent.answer(surface="digest") entry point and
writes a briefing. Non-interactive surface: clarify steps auto-skip with a note. Opens a PR /
writes a file — NEVER auto-commits to main (a self-writing repo looks reckless).
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DASHBOARD_API_KEY", os.environ.get("DASHBOARD_API_KEY", "digest-dev"))

from src.qubot.agent import answer
from src.qubot.retrievers import data_as_of

REPORT_DIR = Path(__file__).resolve().parents[2] / "reports" / "qubot"

# Fixed weekly questions — each maps to a playbook id (GAP 23).
DIGEST_QUESTIONS = [
    "what is spiking this month",                       # playbook: spike_scan
    "what is our median lead time on recalls we caught",  # playbook: lead_time_scoreboard
    "what themes show up in recent complaints",         # playbook: cluster_themes
]


def iso_week_label(d: date | None = None) -> str:
    """ISO week label for digest filename (GAP 72): e.g. 2026-W27."""
    d = d or date.today()
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def build_digest(week: str | None = None) -> str:
    week = week or iso_week_label()
    sections = []
    for q in DIGEST_QUESTIONS:
        ans = answer(q, surface="digest")
        cites = ", ".join(f"{c.id}({c.kind})" for c in ans.citations) or "—"
        clarify_note = ""
        if ans.plan.policy_decision == "clarify":
            clarify_note = "\n- _clarify skipped on digest surface_\n"
        sections.append(
            f"### {q}\n\n{ans.answer}\n\n"
            f"- route: `{ans.plan.route_kind}/{ans.plan.route_id}` · "
            f"llm_calls: {ans.plan.llm_calls} · cost: ${ans.cost_usd:.4f}\n"
            f"- citations: {cites}{clarify_note}"
        )
    body = (
        f"# QualityIQ weekly digest — {week}\n\n"
        f"_Data as of {data_as_of()}. Generated via agent.answer(surface='digest'). "
        f"Clarify steps are auto-skipped with a note. "
        f"This file is written for review — it is never auto-committed to main._\n\n"
        + "\n".join(sections)
    )
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORT_DIR / f"digest_{week}.md"
    out.write_text(body, encoding="utf-8")
    return str(out)


def main() -> int:
    path = build_digest()
    print(f"wrote digest: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())