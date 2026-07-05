#!/usr/bin/env bash
# Re-run the audit's critical checks. Exit 0 only if code fixes pass.
# Live v3 completion (API key) is reported but not required for exit 0.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-.venv/bin/python}"

echo "=== 1. report.py live publish (no APP_ENV) — must NOT ValueError ==="
out=$(env -u APP_ENV -u DASHBOARD_API_KEY -u CLAUDE_API_KEY "$PY" -m eval.qubot.report --mode live --publish 2>&1 || true)
echo "$out"
echo "$out" | grep -q ValueError && { echo "FAIL: ValueError"; exit 1; }
echo "$out" | grep -qE 'MISSING|PUBLISH REFUSED' || { echo "FAIL: expected graceful refuse"; exit 1; }
echo "PASS"

echo "=== 2. import src.config (no APP_ENV, no keys) — must NOT crash ==="
env -u APP_ENV -u DASHBOARD_API_KEY -u CLAUDE_API_KEY "$PY" -c "from src.config import settings; assert settings.is_development"
echo "PASS"

echo "=== 3. publish_offline trials=1 guard ==="
env -u APP_ENV "$PY" -c "
from eval.qubot.report import compute_metrics, publish_offline
bad = {'mode':'offline','run_timestamp':'2026-07-05T00:00:00+00:00','trials':1,'n_cases':1,'surface_parity':True,'context_version':'x','records':[{'route_ok':True,'citation_valid':True,'answer_ok':True,'refuse_ok':None,'over_refusal':0.0,'fast':True,'tier':'easy','latency_ms':5}]}
m = compute_metrics(bad)
try:
    publish_offline(m, bad, require_gates=False)
except SystemExit as e:
    assert 'trials=1' in str(e)
else:
    raise SystemExit('expected refuse')
"
echo "PASS"

echo "=== 4. offline_latest trials=3 ==="
trials=$("$PY" -c "import json; print(json.load(open('eval/qubot/results/offline_latest.json'))['trials'])")
test "$trials" = "3" || { echo "FAIL: trials=$trials"; exit 1; }
echo "PASS"

echo "=== 5. pytest audit tests ==="
QUBOT_DB=eval/qubot/fixtures/eval.duckdb "$PY" -m pytest tests/eval/test_report_bootstrap.py tests/test_followup.py::test_followup_does_not_reroute_on_trigger_words -q
echo "PASS"

echo ""
echo "CODE FIXES: ALL PASS"
echo "LIVE V3: run make eval-live-publish when LLM key is configured (Claude or GLM)"