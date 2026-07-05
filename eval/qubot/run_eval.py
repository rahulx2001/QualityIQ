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

from eval.qubot._bootstrap import bootstrap_eval_env

bootstrap_eval_env()

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"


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
    from src.qubot.db_paths import qubot_db_path

    con = duckdb.connect(qubot_db_path(), read_only=True)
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


def _citation_grounded(ans) -> bool | None:
    """Use verify_citations on deep answers (GAP 38)."""
    from src.ai.grounding import verify_citations
    from src.qubot.synthesize import merge_citable_ids

    if ans.refused or ans.plan.llm_calls == 0:
        return None
    if ans.plan.route_kind not in ("playbook", "strategy", "comparison"):
        return None
    shown = merge_citable_ids(ans.evidence or [])
    report = {
        "answer": ans.answer,
        "citations": [{"id": c.id} for c in (ans.citations or [])],
    }
    return len(verify_citations(report, shown)) == 0


def _progress(msg: str) -> None:
    """Stdout progress for long live runs (flushed for tee/log pipelines)."""
    print(msg, flush=True)


def _apply_context_toggle(enabled: bool):
    """Context ON/OFF ablation (PRD G5 / GAP 25)."""
    import src.qubot.context as ctxmod

    if enabled:
        return None
    original = ctxmod.load_pack

    def _empty_pack(route_id: str):
        return [], ctxmod.context_version([])

    ctxmod.load_pack = _empty_pack
    return original


def run(mode: str, trials: int, *, context_enabled: bool = True, write_latest: bool = True) -> dict:
    if mode == "offline":
        import src.qubot.synthesize as S
        from eval.qubot.offline_stub import offline_call_claude
        S.call_llm = offline_call_claude

    from src.qubot.agent import answer as agent_answer
    from src.qubot import context as ctxmod

    restore = _apply_context_toggle(context_enabled)
    try:
        _, ctx_version = ctxmod.load_pack("sql_aggregate")
        cases = load_cases()
        records = []
        n_cases = len(cases)
        ctx_label = "on" if context_enabled else "off"
        _progress(
            f"[eval] mode={mode} trials={trials} context={ctx_label} — {n_cases} cases"
        )

        for idx, c in enumerate(cases, start=1):
            case_tag = f"[eval] case {idx}/{n_cases} {c['case_id']} ({c['tier']})"
            _progress(f"{case_tag} — starting")
            latencies, results = [], []
            for trial_idx in range(trials):
                if mode == "live":
                    _progress(f"{case_tag} — trial {trial_idx + 1}/{trials}")
                t0 = time.time()
                ans = agent_answer(c["question"], surface="cli")
                latencies.append(int((time.time() - t0) * 1000))
                results.append(ans)
            # Representative trial: median-latency among trials sharing refusal consensus.
            refused_any = any(r.refused for r in results)
            consensus = sorted(
                ((r, lat) for r, lat in zip(results, latencies) if r.refused == refused_any),
                key=lambda pair: pair[1],
            )
            rep = consensus[len(consensus) // 2][0]  # median-latency of the consensus trials

            route_ok = None
            if "expected_route" in c:
                route_ok = all(r.plan.route_id == c["expected_route"] for r in results)

            decision_ok = None
            if "expected_decision" in c:
                decision_ok = all(r.plan.policy_decision == c["expected_decision"] for r in results)

            refuse_ok = None
            if c.get("expected_refuse"):
                refuse_ok = all(
                    r.refused
                    and r.reason_code == c.get("reason_code")
                    and bool(r.suggestions)
                    for r in results
                )

            answer_ok = answer_ok_any = answer_ok_all = None
            if c.get("ground_truth_sql"):
                truth = _ground_truth(c["ground_truth_sql"])
                if truth is not None:
                    per_trial = [_answer_ok(r.answer, truth) for r in results]
                    answer_ok_any = any(per_trial)
                    answer_ok_all = all(per_trial)
                    answer_ok = answer_ok_all if mode == "live" else answer_ok_any

            citation_valid = citation_valid_any = citation_valid_all = None
            per_citation = [_citation_grounded(r) for r in results]
            grounded = [v for v in per_citation if v is not None]
            if grounded:
                citation_valid_any = any(grounded)
                citation_valid_all = all(grounded)
                citation_valid = citation_valid_all if mode == "live" else citation_valid_any
            elif rep.plan.llm_calls > 0 and not rep.refused:
                citation_valid = all(r.reason_code != "citation_unverified" for r in results)

            over_refusal = None
            if not c.get("expected_refuse"):
                over_refusal = any(
                    r.refused and r.reason_code not in (None, "missing_entity")
                    for r in results
                )

            fast = (
                not rep.refused
                and rep.plan.policy_decision in ("proceed", "fallback")
                and rep.plan.llm_calls == 0
            )

            records.append({
                "case_id": c["case_id"], "tier": c["tier"], "question": c["question"],
                "expected_route": c.get("expected_route"),
                "expected_decision": c.get("expected_decision"),
                "got_route": rep.plan.route_id, "route_kind": rep.plan.route_kind,
                "got_decision": rep.plan.policy_decision,
                "route_ok": route_ok, "decision_ok": decision_ok,
                "refuse_ok": refuse_ok, "answer_ok": answer_ok,
                "answer_ok_any": answer_ok_any, "answer_ok_all": answer_ok_all,
                "citation_valid": citation_valid,
                "citation_valid_any": citation_valid_any,
                "citation_valid_all": citation_valid_all,
                "over_refusal": over_refusal,
                "refused": rep.refused, "reason_code": rep.reason_code,
                "fast": fast,
                "latency_ms": statistics.median(latencies), "answer": rep.answer[:200],
                "trials_summary": [
                    {
                        "refused": r.refused,
                        "reason_code": r.reason_code,
                        "route_id": r.plan.route_id,
                        "llm_calls": r.plan.llm_calls,
                        "latency_ms": latencies[i],
                    }
                    for i, r in enumerate(results)
                ],
            })
            max_llm = max(r.plan.llm_calls for r in results)
            _progress(
                f"{case_tag} — done route={rep.plan.route_id} "
                f"llm_calls={max_llm} latency_p50={int(statistics.median(latencies))}ms"
            )

        _progress(f"[eval] finished {n_cases}/{n_cases} cases — surface parity check")
        parity_questions = [
            "what is our median lead time on recalls we caught",
            "how many steering complaints for the Civic this month",
            "who filed ODI 11742988",
        ]
        parity = all(
            agent_answer(q, surface="cli").plan.route_id
            == agent_answer(q, surface="api").plan.route_id
            for q in parity_questions
        )
    finally:
        if restore is not None:
            ctxmod.load_pack = restore

    result = {
        "mode": mode,
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "trials": trials,
        "context_enabled": context_enabled,
        "context_version": ctx_version,
        "surface_parity": parity,
        "n_cases": len(records),
        "records": records,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if write_latest:
        out = RESULTS_DIR / f"{mode}_latest.json"
        out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"wrote {out} ({len(records)} cases, mode={mode}, parity={parity})")
    else:
        print(f"eval complete ({len(records)} cases, mode={mode}, parity={parity}, write_latest=False)")
    return result


def run_context_ablation(mode: str, trials: int) -> dict:
    """Run the harness with context ON and OFF; write comparison JSON only.

    Never overwrites {mode}_latest.json — ablation is a sidecar artifact (§10 audit P1-3).
    """
    _progress(f"[eval] context ablation mode={mode} trials={trials} — pass 1/2 (context ON)")
    on = run(mode, trials, context_enabled=True, write_latest=False)
    _progress(f"[eval] context ablation mode={mode} trials={trials} — pass 2/2 (context OFF)")
    off = run(mode, trials, context_enabled=False, write_latest=False)

    def _rates(recs, key):
        xs = [r[key] for r in recs["records"] if r.get(key) is not None]
        return sum(xs) / len(xs) if xs else None

    def _median_latency(recs) -> float | None:
        xs = [r["latency_ms"] for r in recs["records"] if r.get("latency_ms") is not None]
        return statistics.median(xs) if xs else None

    comparison = {
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "trials": trials,
        "on": {
            "context_version": on["context_version"],
            "routing_accuracy": _rates(on, "route_ok"),
            "answer_accuracy": _rates(on, "answer_ok"),
            "refusal_precision": _rates(on, "refuse_ok"),
            "latency_p50_ms": _median_latency(on),
        },
        "off": {
            "context_version": off["context_version"],
            "routing_accuracy": _rates(off, "route_ok"),
            "answer_accuracy": _rates(off, "answer_ok"),
            "refusal_precision": _rates(off, "refuse_ok"),
            "latency_p50_ms": _median_latency(off),
        },
    }
    out = RESULTS_DIR / f"{mode}_context_ablation.json"
    out.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
    print(f"wrote {out}")
    return comparison


def _ensure_offline_env(mode: str) -> None:
    """Offline eval must not require production secrets (§10.1)."""
    if mode != "live":
        bootstrap_eval_env()
        os.environ.setdefault("QUBOT_SKIP_REPORT", "1")


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--offline", action="store_true")
    g.add_argument("--live", action="store_true")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--context-off", action="store_true", help="Disable context packs for this run")
    ap.add_argument(
        "--context-ablation",
        action="store_true",
        help="Run context ON vs OFF and write comparison JSON",
    )
    args = ap.parse_args()
    mode = "live" if args.live else "offline"
    _ensure_offline_env(mode)
    if args.context_ablation:
        run_context_ablation(mode, args.trials)
    else:
        run(mode, args.trials, context_enabled=not args.context_off)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())