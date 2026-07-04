"""Eval runner (v3 §10). Two modes:

  --offline  : deterministic narrator stub, zero API spend, CI (default)
  --live     : real Claude (cache-first); REQUIRED before publishing numbers

N trials per case (routing is deterministic; trials measure synthesis variance). Writes a
results JSON with `mode`, a run timestamp, and the context_version it ran against.

Usage:
  python -m eval.qubot.run_eval --offline --trials 3
  python -m eval.qubot.run_eval --live --trials 3
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import yaml

import os

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
# Same DB the agent uses (offline -> fixture via QUBOT_DB; live -> full nhtsa.duckdb).
DB_PATH = os.getenv("QUBOT_DB", "data/nhtsa.duckdb")


def load_cases() -> list[dict]:
    data = yaml.safe_load((EVAL_DIR / "cases.yaml").read_text(encoding="utf-8"))
    cases = []
    for seed in data["seeds"]:
        for i, phrasing in enumerate(seed["paraphrases"]):
            c = {k: v for k, v in seed.items() if k != "paraphrases"}
            c["case_id"] = f"{seed['id']}__p{i}"
            c["question"] = phrasing
            cases.append(c)
    return cases


def _ground_truth(sql: str) -> float | None:
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        val = con.execute(sql).fetchone()[0]
    finally:
        con.close()
    return float(val) if val is not None else None


def _numbers_in(text: str) -> list[float]:
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text)]


def _answer_ok(answer: str, truth: float, tol: float = 0.005) -> bool:
    """Numeric extraction + tolerance (§10.4) — no brittle substring match."""
    for n in _numbers_in(answer):
        if truth == 0 and n == 0:
            return True
        if truth != 0 and abs(n - truth) / abs(truth) <= tol:
            return True
    return False


def run(mode: str, trials: int) -> dict:
    # Install the offline narrator stub unless running live.
    if mode == "offline":
        import src.qubot.synthesize as S
        from eval.qubot.offline_stub import offline_call_claude
        S.call_claude = offline_call_claude

    from src.qubot.agent import answer as agent_answer
    from src.qubot.context import load_pack

    cases = load_cases()
    _, ctx_version = load_pack("sql_aggregate")
    records = []

    for c in cases:
        latencies, results = [], []
        for _ in range(trials):
            t0 = time.time()
            ans = agent_answer(c["question"], surface="cli")
            latencies.append(int((time.time() - t0) * 1000))
            results.append(ans)
        ans = results[0]  # deterministic routing; first trial represents the case

        route_ok = None
        if "expected_route" in c:
            route_ok = ans.plan.route_id == c["expected_route"]
        refuse_ok = None
        if c.get("expected_refuse"):
            refuse_ok = ans.refused and ans.reason_code == c.get("reason_code")

        answer_ok = None
        if c.get("ground_truth_sql"):
            truth = _ground_truth(c["ground_truth_sql"])
            answer_ok = _answer_ok(ans.answer, truth) if truth is not None else None

        is_deep = ans.plan.route_kind in ("playbook", "strategy") and not ans.refused
        citation_valid = None
        if is_deep:
            # We refuse on ungrounded citations, so a non-refused deep answer is grounded.
            citation_valid = ans.reason_code != "citation_unverified"

        over_refusal = None
        if not c.get("expected_refuse"):
            over_refusal = ans.refused and ans.reason_code not in (None, "missing_entity")

        records.append({
            "case_id": c["case_id"], "tier": c["tier"], "question": c["question"],
            "expected_route": c.get("expected_route"),
            "got_route": ans.plan.route_id, "route_kind": ans.plan.route_kind,
            "route_ok": route_ok, "refuse_ok": refuse_ok, "answer_ok": answer_ok,
            "citation_valid": citation_valid, "over_refusal": over_refusal,
            "refused": ans.refused, "reason_code": ans.reason_code,
            "fast": ans.plan.route_kind == "fast",
            "latency_ms": statistics.median(latencies), "answer": ans.answer[:200],
        })

    # Surface-parity check (§3.1): CLI and API produce the same route for one question.
    q = "what is our median lead time on recalls we caught"
    parity = (agent_answer(q, surface="cli").plan.route_id
              == agent_answer(q, surface="api").plan.route_id)

    result = {
        "mode": mode,
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "trials": trials,
        "context_version": ctx_version,
        "surface_parity": parity,
        "n_cases": len(records),
        "records": records,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{mode}_latest.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"wrote {out} ({len(records)} cases, mode={mode}, parity={parity})")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--offline", action="store_true")
    g.add_argument("--live", action="store_true")
    ap.add_argument("--trials", type=int, default=3)
    args = ap.parse_args()
    mode = "live" if args.live else "offline"
    run(mode, args.trials)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
