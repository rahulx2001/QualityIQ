# Qubot — grounded analytics workflow for QualityIQ (v3)

A **workflow with an LLM narration step**, not a reasoning agent. Reasoning lives in
auditable code; the LLM only narrates numbers the database computed. Every answer carries a
**Plan** (which policy decision fired, which triggers matched, every retriever call with row
counts, which context files by hash shaped the narration), a `context_version`, and a
`data_as_of`. Built from `v3Implementation/qubot_extension_v3.md`.

## The trust chain

```
extract → policy → plan → validated retrieval → verify → repair(1×) → refuse
```

- **extract** (`extract.py`): deterministic entities (regex + gazetteers). No LLM.
- **policy** (`policy.py`): entity-aware refuse / fallback / clarify / proceed.
- **route** (`router.py`): specificity-scored playbook → strategy → fast → fallback.
- **retrieve** (`retrievers.py`): read-only DuckDB; values bound, identifiers allowlisted.
- **synthesize** (`synthesize.py`): narrate → verify citations → repair once → refuse if
  still ungrounded. Max 2 LLM calls/question.
- **fast path** (`agent.py::_render_fast`): recency + single metric + no "why" → SQL rendered
  deterministically, **LLM skipped**, cost $0.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt

make qubot-db                       # Gate G0: build data/nhtsa.duckdb from real NHTSA data
make context-check                  # drift + shape lint of the context layer
make ask Q="what is spiking this month"
make eval                           # offline eval (fixture DB, 60 cases, N=3)
make gates                          # check the 8 ship gates vs baseline
```

`POST /api/ask` (inherits the existing API key + rate limit) and the weekly digest
(`make digest`) call the **same** `agent.answer(...)` entry point as the CLI.

## Data (Gate G0)

`data/nhtsa.duckdb` has six frozen tables — `complaints`, `recalls`, `weekly_anomalies`
(Phase-3 rolling z-score), `clusters` / `cluster_assignments` (Phase-5 TF-IDF + KMeans),
`backtest_results` (Phase-7 replay). Schemas are frozen verbatim into `context/schemas/*.md`;
`context_lint.py` fails if they drift from the live DB. Regenerate everything with
`make qubot-db` (and the committed offline fixture with `make qubot-fixture`).

## Non-negotiable rule

**The database computes the numbers; the LLM only narrates them.** Comparison mode computes
deltas in SQL; the lead-time median is a DB aggregate; the LLM never does arithmetic.
