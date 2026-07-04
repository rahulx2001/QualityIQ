"""CLI surface: python -m src.qubot.cli "question"  (v3 §13).

Same single entry point as the API and digest (surface parity is eval-checked).
"""
from __future__ import annotations

import sys

from src.qubot.agent import answer


def main(argv: list[str]) -> int:
    if not argv:
        print('usage: python -m src.qubot.cli "your question"')
        return 2
    question = " ".join(argv)
    ans = answer(question, surface="cli")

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
    if ans.suggestions:
        print("Suggestions:", "; ".join(ans.suggestions))
    if ans.report_path:
        print("Report:", ans.report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
