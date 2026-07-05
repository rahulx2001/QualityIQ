"""Eval report + gate checker + publish guard (v3 §10.4, §10.6).

  python -m eval.qubot.report --check-gates --baseline eval/qubot/baseline.json
  python -m eval.qubot.report --publish            # LIVE results only (guard-enforced)
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from eval.qubot._bootstrap import bootstrap_eval_env

bootstrap_eval_env()

from src.config import settings

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
DOCS = Path(__file__).resolve().parents[2] / "docs" / "qubot_eval.md"

# Ship gates: 8 required v3 gates (§10.4) + policy_decision_accuracy (added in fix pass).
GATE_COUNT_NOTE = "8 v3 gates + 1 policy gate = 9 ship gates"

# gate name -> (comparator, threshold). comparator: '>=' or '<='.
# Live publish: refuse results older than this (stale artifact guard).
MAX_LIVE_RESULT_AGE_DAYS = 30

GATES = {
    "routing_accuracy":     (">=", 0.85),
    "citation_valid_rate":  (">=", 0.95),
    "answer_accuracy":      (">=", 0.80),
    "refusal_precision":    (">=", 0.90),
    "over_refusal":         ("<=", 0.05),
    "fast_path_correct":    (">=", 1.00),
    "policy_decision_accuracy": (">=", 1.00),
    "latency_p50_ms":       ("<=", 3000),
    "latency_fast_ms":      ("<=", 1500),
}


def _rate(xs) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def compute_metrics(result: dict) -> dict:
    recs = result["records"]
    m: dict = {}
    m["routing_accuracy"] = _rate([r["route_ok"] for r in recs])
    m["citation_valid_rate"] = _rate([r["citation_valid"] for r in recs])
    m["answer_accuracy"] = _rate([r["answer_ok"] for r in recs])
    m["refusal_precision"] = _rate([r["refuse_ok"] for r in recs])
    m["over_refusal"] = _rate([r["over_refusal"] for r in recs])
    fast = [r for r in recs if r.get("fast")]
    fast_ok = [r["answer_ok"] for r in fast if r.get("answer_ok") is not None]
    m["_fast_case_count"] = len(fast)
    m["fast_path_correct"] = (sum(fast_ok) / len(fast_ok)) if fast_ok else None
    decision_cases = [r for r in recs if r.get("decision_ok") is not None]
    decision_ok = [r["decision_ok"] for r in decision_cases]
    m["_policy_case_count"] = len(decision_cases)
    m["policy_decision_accuracy"] = (
        (sum(decision_ok) / len(decision_ok)) if decision_ok else None
    )
    # Live publish uses stricter all-trials metrics when recorded (§10 audit P2).
    if result.get("mode") == "live":
        ans_all = [r["answer_ok_all"] for r in recs if r.get("answer_ok_all") is not None]
        if ans_all:
            m["answer_accuracy"] = _rate(ans_all)
        cite_all = [r["citation_valid_all"] for r in recs if r.get("citation_valid_all") is not None]
        if cite_all:
            m["citation_valid_rate"] = _rate(cite_all)
    m["latency_p50_ms"] = statistics.median([r["latency_ms"] for r in recs]) if recs else 0
    m["latency_fast_ms"] = (statistics.median([r["latency_ms"] for r in fast]) if fast else 0)
    # per-tier routing breakdown (published, never a single headline number)
    tier = defaultdict(list)
    for r in recs:
        if r.get("route_ok") is not None:
            tier[r["tier"]].append(r["route_ok"])
    m["_per_tier_routing"] = {t: f"{sum(v)}/{len(v)}" for t, v in sorted(tier.items())}
    refuse = [r["refuse_ok"] for r in recs if r.get("refuse_ok") is not None]
    if refuse:
        m["_per_tier_routing"]["refuse"] = f"{sum(refuse)}/{len(refuse)}"
    m["_surface_parity"] = result.get("surface_parity")
    m["_context_version"] = result.get("context_version")
    m["_mode"] = result.get("mode")
    m["_trials"] = result.get("trials")
    return m


def _fmt_metric(val: float | int | None) -> str:
    if val is None:
        return "n/a"
    if isinstance(val, float):
        return f"{val:.3f}"
    return str(val)


def check_gates(
    m: dict,
    baseline: dict | None,
    *,
    strict_publish: bool = False,
) -> tuple[bool, list[str]]:
    lines, ok = [], True
    for name, (cmp, thr) in GATES.items():
        val = m.get(name)
        if val is None:
            lines.append(f"  {name:22s}  n/a")
            continue
        passed = (val >= thr) if cmp == ">=" else (val <= thr)
        ok = ok and passed
        lines.append(f"  [{'PASS' if passed else 'FAIL'}] {name:22s} {val:>8.3f} {cmp} {thr}")
    if not m.get("_surface_parity", True):
        ok = False
        lines.append("  [FAIL] surface_parity            CLI != API route")
    if m.get("_fast_case_count", 0) == 0:
        ok = False
        lines.append("  [FAIL] fast_path_correct       no fast-path cases in eval set")
    if m.get("_policy_case_count", 0) == 0:
        ok = False
        lines.append("  [FAIL] policy_decision_accuracy  no expected_decision cases in eval set")
    trials = m.get("_trials")
    mode = m.get("_mode")
    if mode in ("offline", "live") and (trials is None or trials < 3):
        ok = False
        lines.append(
            f"  [FAIL] trials_count              {trials} < 3 (v3 §10.4 requires N=3 artifact)"
        )
    # Regression vs baseline (0 drops), tied to the context_version it was measured against.
    if baseline:
        for key in (
            "routing_accuracy", "answer_accuracy", "refusal_precision",
            "citation_valid_rate", "fast_path_correct", "policy_decision_accuracy",
            "over_refusal",
        ):
            base, cur = baseline.get("metrics", {}).get(key), m.get(key)
            if base is not None and cur is not None and cur < base - 1e-9:
                ok = False
                lines.append(f"  [FAIL] regression {key}: {cur:.3f} < baseline {base:.3f}")
        bctx = baseline.get("context_version")
        cur_ctx = m.get("_context_version")
        if bctx and cur_ctx and bctx != cur_ctx:
            msg = (
                f"  [{'FAIL' if strict_publish else 'warn'}] context_version drift "
                f"({bctx[:8]} -> {str(cur_ctx)[:8]})"
            )
            lines.append(msg)
            if strict_publish:
                ok = False
    return ok, lines


def _validate_result_freshness(result: dict, *, mode: str) -> None:
    """Reject stale or wrong-mode artifacts at publish time."""
    ts = result.get("run_timestamp")
    if not ts:
        raise SystemExit(f"PUBLISH REFUSED: {mode} results missing run_timestamp")
    try:
        run_at = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if run_at.tzinfo is None:
            run_at = run_at.replace(tzinfo=timezone.utc)
    except ValueError:
        raise SystemExit(f"PUBLISH REFUSED: invalid run_timestamp {ts!r}")
    age = datetime.now(timezone.utc) - run_at
    if mode == "live" and age > timedelta(days=MAX_LIVE_RESULT_AGE_DAYS):
        raise SystemExit(
            f"PUBLISH REFUSED: live results are {age.days} days old "
            f"(max {MAX_LIVE_RESULT_AGE_DAYS}) — re-run make eval-live-publish"
        )


def load_latest(mode: str) -> dict:
    path = RESULTS_DIR / f"{mode}_latest.json"
    if not path.exists():
        raise SystemExit(f"MISSING: {path} — run eval for mode={mode} first")
    return json.loads(path.read_text())


def validate_live_publish_ready() -> None:
    """Pre-flight before live publish (Feature 1 §6)."""
    from src.ai.claude_client import PRICING_PLACEHOLDER

    if not settings.llm_configured:
        key_name = "NVIDIA_API_KEY" if settings.llm_provider == "glm" else "CLAUDE_API_KEY"
        raise SystemExit(
            f"PUBLISH REFUSED: LLM_PROVIDER={settings.llm_provider} but {key_name} is not configured"
        )
    if PRICING_PLACEHOLDER:
        raise SystemExit(
            "PUBLISH REFUSED: PRICING_PLACEHOLDER is True — configure real token rates first"
        )
    live_path = RESULTS_DIR / "live_latest.json"
    if not live_path.exists():
        raise SystemExit(f"PUBLISH REFUSED: missing {live_path}")
    live = json.loads(live_path.read_text())
    if live.get("mode") != "live":
        raise SystemExit("PUBLISH REFUSED: live_latest.json is not from a --live run")
    live_trials = live.get("trials")
    if live_trials is None or live_trials < 3:
        raise SystemExit(
            f"PUBLISH REFUSED: live_latest.json trials={live_trials} (requires N=3)"
        )


def _validate_ablation_for_publish(mode: str, result: dict) -> None:
    """Ablation sidecar must match publish mode, N=3, and be no older than the result."""
    path = RESULTS_DIR / f"{mode}_context_ablation.json"
    if not path.exists():
        if mode == "live":
            raise SystemExit(
                f"PUBLISH REFUSED: missing {path} — run live eval with --context-ablation"
            )
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("mode") != mode:
        raise SystemExit(
            f"PUBLISH REFUSED: ablation mode={data.get('mode')!r} does not match publish mode={mode}"
        )
    trials = data.get("trials")
    if trials is None or trials < 3:
        raise SystemExit(f"PUBLISH REFUSED: ablation trials={trials} (requires N=3)")
    abl_ts = data.get("run_timestamp")
    res_ts = result.get("run_timestamp")
    if abl_ts and res_ts:
        try:
            abl_at = datetime.fromisoformat(abl_ts.replace("Z", "+00:00"))
            res_at = datetime.fromisoformat(res_ts.replace("Z", "+00:00"))
            if abl_at.tzinfo is None:
                abl_at = abl_at.replace(tzinfo=timezone.utc)
            if res_at.tzinfo is None:
                res_at = res_at.replace(tzinfo=timezone.utc)
            if abl_at < res_at - timedelta(hours=24):
                raise SystemExit(
                    "PUBLISH REFUSED: ablation artifact is stale relative to latest results"
                )
        except ValueError:
            pass


def _ablation_section(mode: str) -> str:
    """PRD G5: context ON/OFF comparison table when ablation JSON exists."""
    path = RESULTS_DIR / f"{mode}_context_ablation.json"
    if not path.exists():
        return ""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("mode") != mode:
        return ""
    on, off = data.get("on", {}), data.get("off", {})

    def _row(label: str, block: dict) -> str:
        lat = block.get("latency_p50_ms")
        lat_s = f"{lat:.0f}" if isinstance(lat, (int, float)) else "n/a"
        return (
            f"| {label} | {block.get('routing_accuracy', 'n/a')} | "
            f"{block.get('answer_accuracy', 'n/a')} | "
            f"{block.get('refusal_precision', 'n/a')} | "
            f"{lat_s} | "
            f"`{str(block.get('context_version', ''))[:12]}` |"
        )

    return f"""
## Context ON/OFF ablation (PRD G5)

_Run: {data.get('run_timestamp', 'unknown')} · mode: {mode} · trials: {data.get('trials', '?')}_

| variant | routing | answer | refusal | latency p50 (ms) | context_version |
|---------|---------|--------|---------|------------------|-----------------|
{_row('ON', on)}
{_row('OFF', off)}

> Offline ablation uses the deterministic narrator stub; live ablation (`make eval-live` with
> `--context-ablation`) is required to measure real narration impact.
"""


def publish_offline(
    m: dict,
    result: dict,
    *,
    baseline: dict | None = None,
    require_gates: bool = True,
) -> None:
    """Write docs/qubot_eval.md from offline CI results (interim until live publish)."""
    _validate_result_freshness(result, mode="offline")
    trials = result.get("trials")
    if trials is None or trials < 3:
        raise SystemExit(f"PUBLISH REFUSED: offline trials={trials} (requires N=3)")
    if require_gates:
        ok, lines = check_gates(m, baseline, strict_publish=True)
        print("\n=== Ship gates (offline publish guard) ===")
        print("\n".join(lines))
        if not ok:
            raise SystemExit("PUBLISH REFUSED: offline ship gates failed")
    _validate_ablation_for_publish("offline", result)
    tiers = "\n".join(f"| {t} | {v} |" for t, v in m["_per_tier_routing"].items())
    body = f"""# Qubot eval results (OFFLINE CI)

> **Note:** Ship gates below are from the deterministic offline harness (fixture DB, stub narrator).
> Re-run with `python -m eval.qubot.run_eval --live --trials 3` and
> `python -m eval.qubot.report --mode live --publish` to replace this table with live Claude numbers.

_Run: {result['run_timestamp']} · context_version `{str(m['_context_version'])[:12]}` ·
trials {result.get('trials')} · n={result['n_cases']}_

## Ship gates

_{GATE_COUNT_NOTE}._

| metric | value | gate |
|--------|-------|------|
| routing accuracy | {_fmt_metric(m.get('routing_accuracy'))} | >= 0.85 |
| citation-valid rate | {_fmt_metric(m.get('citation_valid_rate'))} | >= 0.95 |
| answer accuracy | {_fmt_metric(m.get('answer_accuracy'))} | >= 0.80 |
| refusal precision | {_fmt_metric(m.get('refusal_precision'))} | >= 0.90 |
| over-refusal | {_fmt_metric(m.get('over_refusal'))} | <= 0.05 |
| fast-path correctness | {_fmt_metric(m.get('fast_path_correct'))} | == 1.00 |
| policy-decision accuracy | {_fmt_metric(m.get('policy_decision_accuracy'))} | == 1.00 |
| latency p50 (ms) | {_fmt_metric(m.get('latency_p50_ms'))} | <= 3000 |
| latency fast (ms) | {_fmt_metric(m.get('latency_fast_ms'))} | <= 1500 |

## Routing accuracy by tier

| tier | correct |
|------|---------|
{tiers}
{_ablation_section('offline')}
"""
    DOCS.write_text(body, encoding="utf-8")
    print(f"published offline table to {DOCS}")


def _ensure_live_baseline(m: dict, result: dict, baseline: dict | None) -> dict:
    """Pin baseline_live.json on first live publish (empty placeholder → current metrics)."""
    path = EVAL_DIR / "baseline_live.json"
    if baseline and baseline.get("metrics"):
        return baseline
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("metrics"):
            return existing
    pinned = {
        "context_version": m["_context_version"],
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "mode": "live",
        "trials": m.get("_trials"),
        "metrics": {k: v for k, v in m.items() if not k.startswith("_")},
    }
    path.write_text(json.dumps(pinned, indent=2), encoding="utf-8")
    print(f"pinned first-live baseline to {path.name}")
    return pinned


def publish(
    m: dict,
    result: dict,
    *,
    baseline: dict | None = None,
    require_gates: bool = True,
) -> None:
    validate_live_publish_ready()
    baseline = _ensure_live_baseline(m, result, baseline)
    if result.get("mode") != "live":
        raise SystemExit(
            "PUBLISH REFUSED: results are not from a --live run. "
            "docs/qubot_eval.md must render only from real live results "
            "(mode: live + run timestamp inside the results JSON)."
        )
    _validate_result_freshness(result, mode="live")
    if require_gates:
        ok, lines = check_gates(m, baseline, strict_publish=True)
        print("\n=== Ship gates (publish guard) ===")
        print("\n".join(lines))
        if not ok:
            raise SystemExit("PUBLISH REFUSED: ship gates failed")
    _validate_ablation_for_publish("live", result)
    DOCS.parent.mkdir(parents=True, exist_ok=True)
    tiers = "\n".join(f"| {t} | {v} |" for t, v in m["_per_tier_routing"].items())
    body = f"""# Qubot eval results (LIVE)

_Run: {result['run_timestamp']} · context_version `{str(m['_context_version'])[:12]}` ·
trials {result.get('trials')} · n={result['n_cases']}_

## Ship gates

_{GATE_COUNT_NOTE}._

| metric | value | gate |
|--------|-------|------|
| routing accuracy | {_fmt_metric(m.get('routing_accuracy'))} | >= 0.85 |
| citation-valid rate | {_fmt_metric(m.get('citation_valid_rate'))} | >= 0.95 |
| answer accuracy | {_fmt_metric(m.get('answer_accuracy'))} | >= 0.80 |
| refusal precision | {_fmt_metric(m.get('refusal_precision'))} | >= 0.90 |
| over-refusal | {_fmt_metric(m.get('over_refusal'))} | <= 0.05 |
| fast-path correctness | {_fmt_metric(m.get('fast_path_correct'))} | == 1.00 |
| policy-decision accuracy | {_fmt_metric(m.get('policy_decision_accuracy'))} | == 1.00 |
| latency p50 (ms) | {_fmt_metric(m.get('latency_p50_ms'))} | <= 3000 |
| latency fast (ms) | {_fmt_metric(m.get('latency_fast_ms'))} | <= 1500 |

## Routing accuracy by tier

| tier | correct |
|------|---------|
{tiers}
{_ablation_section('live')}
"""
    DOCS.write_text(body, encoding="utf-8")
    print(f"published {DOCS}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="offline", choices=["offline", "live"])
    ap.add_argument("--check-gates", action="store_true")
    ap.add_argument("--baseline", type=str)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument(
        "--publish-offline",
        action="store_true",
        help="Write docs/qubot_eval.md from offline results (interim CI table)",
    )
    ap.add_argument("--write-baseline", action="store_true")
    args = ap.parse_args()

    result = load_latest(args.mode)
    m = compute_metrics(result)

    print(f"\n=== Qubot eval ({args.mode}) — {result['n_cases']} cases ===")
    for k, v in m.items():
        if not k.startswith("_"):
            print(f"  {k:22s} {v:.3f}" if isinstance(v, float) else f"  {k:22s} {v}")
    print("  per-tier routing:", m["_per_tier_routing"])
    print("  surface_parity:", m["_surface_parity"])

    if args.write_baseline:
        baseline = {
            "context_version": m["_context_version"],
            "measured_at": datetime.now(timezone.utc).isoformat(),
            "mode": args.mode,
            "trials": m.get("_trials"),
            "metrics": {k: v for k, v in m.items() if not k.startswith("_")},
        }
        out = EVAL_DIR / ("baseline_live.json" if args.mode == "live" else "baseline.json")
        out.write_text(json.dumps(baseline, indent=2), encoding="utf-8")
        print(f"wrote {out.name}")

    if args.check_gates:
        baseline = json.loads(Path(args.baseline).read_text()) if args.baseline else None
        ok, lines = check_gates(m, baseline, strict_publish=True)
        print("\n=== Ship gates ===")
        print("\n".join(lines))
        print("\nRESULT:", "ALL GATES GREEN" if ok else "GATES FAILED")
        if not ok:
            return 1

    if args.publish:
        baseline_data = (
            json.loads(Path(args.baseline).read_text()) if args.baseline else None
        )
        publish(m, result, baseline=baseline_data, require_gates=True)
    if args.publish_offline:
        if args.mode != "offline":
            raise SystemExit("--publish-offline requires --mode offline")
        baseline_data = (
            json.loads(Path(args.baseline).read_text()) if args.baseline else None
        )
        publish_offline(m, result, baseline=baseline_data, require_gates=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
