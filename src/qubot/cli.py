"""CLI surface: python -m src.qubot [subcommand] ...  (v3 §13).

Backward compatible:
  python -m src.qubot "what is spiking this month"
  python -m src.qubot ask "what is spiking this month"
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# CLI is a local dev surface — do not require production secrets.
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DASHBOARD_API_KEY", os.environ.get("DASHBOARD_API_KEY", "cli-dev"))

from src.qubot.agent import answer
from src.qubot.context_lint import lint_context

SUBCOMMANDS = frozenset({"ask", "report", "eval", "context"})
EVAL_RESULTS = Path(__file__).resolve().parents[2] / "eval" / "qubot" / "results"


def _print_answer(question: str, ans) -> None:
    print(f"\nQ: {question}\n")
    if ans.refused:
        print(f"[refused: {ans.reason_code}] {ans.answer}")
    else:
        print(ans.answer)
    if ans.citations:
        print("\nCitations:", ", ".join(f"{c.id}({c.kind})" for c in ans.citations))
    print(
        f"\nroute={ans.plan.route_kind}/{ans.plan.route_id} "
        f"depth={ans.plan.depth} llm_calls={ans.plan.llm_calls} "
        f"cost=${ans.cost_usd:.4f} latency={ans.latency_ms}ms "
        f"data_as_of={ans.data_as_of}"
    )
    if ans.plan.followup_changes:
        print("followup_changes:", ", ".join(ans.plan.followup_changes))
    if ans.plan.parent_plan_id:
        print(f"parent_plan_id={ans.plan.parent_plan_id}")
    if ans.suggestions:
        print("Suggestions:", "; ".join(ans.suggestions))
    if ans.report_path:
        print("Report:", ans.report_path)


def _cmd_ask(argv: list[str]) -> int:
    if not argv:
        print('usage: python -m src.qubot ask "your question"')
        return 2
    question = " ".join(argv)
    ans = answer(question, surface="cli")
    _print_answer(question, ans)
    return 0


def _cmd_report(argv: list[str]) -> int:
    if not argv or argv[0] != "latest":
        print("usage: python -m src.qubot report latest")
        return 2
    from src.qubot.report_export import collect_reports

    entries = collect_reports(limit=1, include_eval=False)
    if not entries:
        print("No curated reports found in reports/qubot/ (run `make ask Q=\"...\"`)")
        return 1
    print(entries[0].path.read_text(encoding="utf-8"))
    return 0


def _summarize_result(path: Path) -> str:
    if not path.exists():
        return "missing"
    data = json.loads(path.read_text(encoding="utf-8"))
    return (
        f"mode={data.get('mode')} trials={data.get('trials')} "
        f"n={data.get('n_cases')} at={data.get('run_timestamp', '?')[:19]}"
    )


def _cmd_eval(argv: list[str]) -> int:
    if not argv or argv[0] != "status":
        print("usage: python -m src.qubot eval status")
        return 2
    print("Eval artifact status:")
    print(f"  offline_latest.json: {_summarize_result(EVAL_RESULTS / 'offline_latest.json')}")
    print(f"  live_latest.json:    {_summarize_result(EVAL_RESULTS / 'live_latest.json')}")
    abl_off = EVAL_RESULTS / "offline_context_ablation.json"
    abl_live = EVAL_RESULTS / "live_context_ablation.json"
    print(f"  offline ablation:    {'present' if abl_off.exists() else 'missing'}")
    print(f"  live ablation:       {'present' if abl_live.exists() else 'missing'}")
    return 0


def _cmd_context(argv: list[str]) -> int:
    if not argv or argv[0] != "check":
        print("usage: python -m src.qubot context check")
        return 2
    violations = lint_context()
    if violations:
        print("CONTEXT LINT FAILED:")
        for v in violations:
            print("  -", v)
        return 1
    print("context lint OK (drift + shape checks pass)")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(
            "usage:\n"
            '  python -m src.qubot "question"\n'
            '  python -m src.qubot ask "question"\n'
            "  python -m src.qubot report latest\n"
            "  python -m src.qubot eval status\n"
            "  python -m src.qubot context check"
        )
        return 2
    if argv[0] in SUBCOMMANDS:
        dispatch = {
            "ask": _cmd_ask,
            "report": _cmd_report,
            "eval": _cmd_eval,
            "context": _cmd_context,
        }
        return dispatch[argv[0]](argv[1:])
    return _cmd_ask(argv)


if __name__ == "__main__":
    raise SystemExit(main())