"""Live eval readiness checklist (v3 D5 / §10.6).

Validates pipeline wiring without spending API credits. Exits 0 when infrastructure is
complete; lists blockers (typically CLAUDE_API_KEY) separately from wiring failures.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DASHBOARD_API_KEY", "live-check-dev")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass
EVAL = ROOT / "eval" / "qubot"
RESULTS = EVAL / "results"


def _check(name: str, ok: bool, detail: str = "") -> bool:
    mark = "OK" if ok else "FAIL"
    line = f"  [{mark}] {name}"
    if detail:
        line += f" — {detail}"
    print(line)
    return ok


def main() -> int:
    print("Live readiness checklist (infrastructure):")
    ok = True

    ok &= _check("baseline_live.json exists", (EVAL / "baseline_live.json").exists())
    ok &= _check("check_live_eval_prereqs.py exists", (ROOT / "scripts" / "check_live_eval_prereqs.py").exists())
    ok &= _check("Makefile eval-live-publish target", "eval-live-publish" in (ROOT / "Makefile").read_text())

    from src.ai.claude_client import PRICING_PLACEHOLDER

    ok &= _check("PRICING_PLACEHOLDER is False", not PRICING_PLACEHOLDER)

    from src.config import settings

    has_key = settings.llm_configured
    key_label = (
        "NVIDIA_API_KEY configured"
        if settings.llm_provider == "glm"
        else "CLAUDE_API_KEY configured"
    )
    _check(
        f"{key_label} (LLM_PROVIDER={settings.llm_provider})",
        has_key,
        "required only to execute live eval",
    )
    live_path = RESULTS / "live_latest.json"
    has_live = live_path.exists()
    _check("live_latest.json present", has_live, "created by make eval-live-publish")
    if has_live:
        live = json.loads(live_path.read_text())
        ok &= _check("live_latest mode=live", live.get("mode") == "live")
        ok &= _check("live_latest trials>=3", (live.get("trials") or 0) >= 3)

    baseline = json.loads((EVAL / "baseline_live.json").read_text()) if (EVAL / "baseline_live.json").exists() else {}
    pinned = bool(baseline.get("metrics"))
    _check(
        "baseline_live metrics pinned",
        pinned,
        "run make eval-live-baseline after first live eval",
    )

    abl = RESULTS / "live_context_ablation.json"
    _check("live_context_ablation.json", abl.exists(), "created by eval-live-publish ablation step")

    if not ok:
        print("\nRESULT: wiring/infrastructure issues — fix before live publish.")
        return 1
    if not has_key:
        key_name = "NVIDIA_API_KEY" if settings.llm_provider == "glm" else "CLAUDE_API_KEY"
        print(f"\nRESULT: PIPELINE WIRED — execution blocked on {key_name}.")
        print(f"  Next: set LLM_PROVIDER={settings.llm_provider} and {key_name} in .env → make eval-live-publish")
        return 0
    if not has_live or not pinned:
        print("\nRESULT: PIPELINE WIRED — live artifacts missing.")
        print("  Next: make eval-live-publish  (pins baseline + publishes on first success)")
        return 0
    print("\nRESULT: LIVE EXECUTION COMPLETE — docs/qubot_eval.md may use live results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())