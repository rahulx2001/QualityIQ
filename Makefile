# Qubot v3 convenience targets. Offline targets use the committed fixture (zero API spend).
FIXTURE = eval/qubot/fixtures/eval.duckdb
PY = .venv/bin/python
# Offline/CLI targets must not require CLAUDE_API_KEY (zero API spend).
# Force dev env for Qubot Make targets (overrides hostile parent-shell APP_ENV=production).
export APP_ENV := development
export DASHBOARD_API_KEY := devkey
export PYTHONPATH := .

.PHONY: qubot-db qubot-fixture context-check refresh-g0 test eval eval-offline-full eval-live eval-live-baseline eval-live-publish eval-live-check gates baseline digest ask e2e-browser qubot-report-index qubot-report-bundle qubot-report-pr qubot-clean-eval-reports

test:                ## run pytest via pinned venv (do not use global pytest)
	$(PY) -m pytest tests/ -q

qubot-clean-eval-reports:  ## remove eval-harness report noise (keeps index + digest)
	@find reports/qubot -maxdepth 1 -name '20*.md' ! -name 'digest_*' -delete 2>/dev/null || true
	@echo "cleaned eval report artifacts"

qubot-db:            ## Gate G0 — build data/nhtsa.duckdb from real NHTSA data
	$(PY) -m scripts.build_nhtsa_duckdb

qubot-fixture:       ## rebuild the committed offline fixture DB
	$(PY) -m scripts.build_nhtsa_duckdb --fixture

context-check:       ## drift + shape lint of the context layer
	QUBOT_DB=$(FIXTURE) $(PY) -m src.qubot.context_lint

refresh-g0:          ## rewrite context/schemas/*.md from live DESCRIBE + row counts
	$(PY) scripts/refresh_g0_schemas.py --fixture

eval:                ## offline eval (fixture DB, N=3)
	QUBOT_SKIP_REPORT=1 QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.run_eval --offline --trials 3

eval-live:           ## live eval (real LLM; needs CLAUDE_API_KEY or NVIDIA_API_KEY; uses data/nhtsa.duckdb)
	$(PY) -m eval.qubot.run_eval --live --trials 3

eval-live-baseline:  ## write baseline_live.json from latest live run (first-time pin)
	$(PY) scripts/check_live_eval_prereqs.py
	$(PY) -m eval.qubot.report --mode live --write-baseline

eval-live-publish:   ## live eval + ablation + pin baseline + gates + publish
	$(PY) scripts/check_live_eval_prereqs.py
	$(PY) -m eval.qubot.run_eval --live --trials 3
	$(PY) -m eval.qubot.run_eval --live --trials 3 --context-ablation
	$(PY) -m eval.qubot.report --mode live --write-baseline
	$(PY) -m eval.qubot.report --mode live --check-gates --baseline eval/qubot/baseline_live.json
	$(PY) -m eval.qubot.report --mode live --publish --baseline eval/qubot/baseline_live.json

eval-live-check:     ## verify live pipeline wiring (passes without API key; lists blockers)
	$(PY) scripts/live_readiness_check.py

gates:               ## check ship gates vs baseline
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --check-gates --baseline eval/qubot/baseline.json

baseline:            ## (re)write baseline.json from the latest offline run
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --write-baseline

digest:              ## build the weekly digest briefing
	QUBOT_DB=$(FIXTURE) $(PY) -m src.qubot.digest

ask:                 ## ask a question, e.g. make ask Q="what is spiking this month"
	$(PY) -m src.qubot.cli "$(Q)"

e2e-browser:         ## Playwright browser E2E (pip install -r requirements-e2e.txt && playwright install chromium)
	@if ! $(PY) -c "import playwright" 2>/dev/null; then \
	  echo "SKIP: install optional deps — pip install -r requirements-e2e.txt && playwright install chromium"; \
	elif ! $(PY) -c "import uvicorn" 2>/dev/null; then \
	  echo "SKIP: uvicorn missing — pip install -r requirements-e2e.txt"; \
	else \
	  $(PY) -m pytest tests/e2e/test_browser_omnibox.py -q; \
	fi

eval-offline-full:   ## N=3 eval + ablation + gates + publish (CI parity)
	QUBOT_SKIP_REPORT=1 QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.run_eval --offline --trials 3
	QUBOT_SKIP_REPORT=1 QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.run_eval --offline --trials 3 --context-ablation
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --check-gates --baseline eval/qubot/baseline.json
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --publish-offline --baseline eval/qubot/baseline.json

qubot-report-index:  ## regenerate reports/qubot/index.md (curated; INCLUDE_EVAL=1 for all)
	$(PY) -c "import os; from src.qubot.report_export import write_index; print(write_index(include_eval=os.getenv('INCLUDE_EVAL')=='1'))"

qubot-report-bundle: ## curated index (excludes eval noise; INCLUDE_EVAL=1 for all)
	$(PY) -c "import os; from src.qubot.report_export import bundle_reports; print(bundle_reports(include_eval=os.getenv('INCLUDE_EVAL')=='1'))"

qubot-report-pr:     ## optional gh PR (DRY_RUN=1 prints cmds; ALLOW_DIRTY=1 to run dirty)
	@if [ -n "$$DRY_RUN" ]; then \
	  $(PY) -c "import os; from src.qubot.report_export import create_report_pr; raise SystemExit(create_report_pr(dry_run=True, allow_dirty=os.getenv('ALLOW_DIRTY')=='1'))"; \
	else \
	  $(PY) -c "import os; from src.qubot.report_export import create_report_pr; raise SystemExit(create_report_pr(allow_dirty=os.getenv('ALLOW_DIRTY')=='1'))"; \
	fi
