# Qubot v3 convenience targets. Offline targets use the committed fixture (zero API spend).
FIXTURE = eval/qubot/fixtures/eval.duckdb
PY = .venv/bin/python

.PHONY: qubot-db qubot-fixture context-check eval eval-live gates baseline digest ask

qubot-db:            ## Gate G0 — build data/nhtsa.duckdb from real NHTSA data
	$(PY) -m scripts.build_nhtsa_duckdb

qubot-fixture:       ## rebuild the committed offline fixture DB
	$(PY) -m scripts.build_nhtsa_duckdb --fixture

context-check:       ## drift + shape lint of the context layer
	QUBOT_DB=$(FIXTURE) $(PY) -m src.qubot.context_lint

eval:                ## offline eval (fixture DB, N=3)
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.run_eval --offline --trials 3

eval-live:           ## live eval (real Claude; needs CLAUDE_API_KEY; uses data/nhtsa.duckdb)
	$(PY) -m eval.qubot.run_eval --live --trials 3

gates:               ## check ship gates vs baseline
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --check-gates --baseline eval/qubot/baseline.json

baseline:            ## (re)write baseline.json from the latest offline run
	QUBOT_DB=$(FIXTURE) $(PY) -m eval.qubot.report --mode offline --write-baseline

digest:              ## build the weekly digest briefing
	QUBOT_DB=$(FIXTURE) $(PY) -m src.qubot.digest

ask:                 ## ask a question, e.g. make ask Q="what is spiking this month"
	$(PY) -m src.qubot.cli "$(Q)"
