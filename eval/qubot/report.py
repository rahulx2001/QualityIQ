"""Eval report + gate checker + publish guard (v3 §10.4, §10.6).

  python -m eval.qubot.report --check-gates --baseline eval/qubot/baseline.json
  python -m eval.qubot.report --publish            # LIVE results only (guard-enforced)
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
DOCS = Path(__file__).resolve().parents[2] / "docs" / "qubot_eval.md"

# gate name -> (comparator, threshold). comparator: '>=' or '<='.
GATES = {
    "routing_accuracy":     (">=", 0.85),
    "citation_valid_rate":  (">=", 0.95),
    "answer_accuracy":      (">=", 0.80),
    "refusal_precision":    (">=", 0.90),
    "over_refusal":         ("<=", 0.05),
    "fast_path_correct":    (">=", 1.00),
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
    fast = [r for r in recs if r["fast"]]
    # Fast-path correctness: direct answer-accuracy on fast cases (no synthesis to check).
    fast_ok = [r["answer_ok"] for r in fast if r["answer_ok"] is not None]
    m["fast_path_correct"] = (sum(fast_ok) / len(fast_ok)) if fast_ok else 1.0
    m["latency_p50_ms"] = statistics.median([r["latency_ms"] for r in recs]) if recs else 0
    m["latency_fast_ms"] = (statistics.median([r["latency_ms"] for r in fast]) if fast else 0)
    # per-tier routing breakdown (published, never a single headline number)
    tier = defaultdict(list)
    for r in recs:
        if r["route_ok"] is not None:
            tier[r["tier"]].append(r["route_ok"])
    m["_per_tier_routing"] = {t: f"{sum(v)}/{len(v)}" for t, v in sorted(tier.items())}
    m["_surface_parity"] = result.get("surface_parity")
    m["_context_version"] = result.get("context_version")
    m["_mode"] = result.get("mode")
    return m


def check_gates(m: dict, baseline: dict | None) -> tuple[bool, list[str]]:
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
    # Regression vs baseline (0 drops), tied to the context_version it was measured against.
    if baseline:
        for key in ("routing_accuracy", "answer_accuracy", "refusal_precision"):
            base, cur = baseline.get("metrics", {}).get(key), m.get(key)
            if base is not None and cur is not None and cur < base - 1e-9:
                ok = False
                lines.append(f"  [FAIL] regression {key}: {cur:.3f} < baseline {base:.3f}")
        bctx = baseline.get("context_version")
        if bctx and bctx != m.get("_context_version"):
            lines.append(f"  [warn] context_version changed since baseline "
                         f"({bctx[:8]} -> {str(m.get('_context_version'))[:8]})")
    return ok, lines


def load_latest(mode: str) -> dict:
    return json.loads((RESULTS_DIR / f"{mode}_latest.json").read_text())


def publish(m: dict, result: dict) -> None:
    # PUBLISH GUARD (§10.6): refuse to write placeholder numbers.
    if result.get("mode") != "live":
        raise SystemExit(
            "PUBLISH REFUSED: results are not from a --live run. "
            "docs/qubot_eval.md must render only from real live results "
            "(mode: live + run timestamp inside the results JSON)."
        )
    DOCS.parent.mkdir(parents=True, exist_ok=True)
    tiers = "\n".join(f"| {t} | {v} |" for t, v in m["_per_tier_routing"].items())
    body = f"""# Qubot eval results (LIVE)

_Run: {result['run_timestamp']} · context_version `{str(m['_context_version'])[:12]}` ·
trials {result.get('trials')} · n={result['n_cases']}_

## Ship gates

| metric | value | gate |
|--------|-------|------|
| routing accuracy | {m['routing_accuracy']:.3f} | >= 0.85 |
| citation-valid rate | {m['citation_valid_rate']:.3f} | >= 0.95 |
| answer accuracy | {m['answer_accuracy']:.3f} | >= 0.80 |
| refusal precision | {m['refusal_precision']:.3f} | >= 0.90 |
| over-refusal | {m['over_refusal']:.3f} | <= 0.05 |
| fast-path correctness | {m['fast_path_correct']:.3f} | == 1.00 |
| latency p50 (ms) | {m['latency_p50_ms']:.0f} | <= 3000 |
| latency fast (ms) | {m['latency_fast_ms']:.0f} | <= 1500 |

## Routing accuracy by tier

| tier | correct |
|------|---------|
{tiers}
"""
    DOCS.write_text(body, encoding="utf-8")
    print(f"published {DOCS}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="offline", choices=["offline", "live"])
    ap.add_argument("--check-gates", action="store_true")
    ap.add_argument("--baseline", type=str)
    ap.add_argument("--publish", action="store_true")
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
        baseline = {"context_version": m["_context_version"],
                    "measured_at": datetime.now(timezone.utc).isoformat(),
                    "mode": args.mode,
                    "metrics": {k: v for k, v in m.items() if not k.startswith("_")}}
        Path(EVAL_DIR / "baseline.json").write_text(json.dumps(baseline, indent=2))
        print("wrote baseline.json")

    if args.check_gates:
        baseline = json.loads(Path(args.baseline).read_text()) if args.baseline else None
        ok, lines = check_gates(m, baseline)
        print("\n=== Ship gates ===")
        print("\n".join(lines))
        print("\nRESULT:", "ALL GATES GREEN" if ok else "GATES FAILED")
        if not ok:
            return 1

    if args.publish:
        publish(m, result)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
