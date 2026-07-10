# legacy/ — v1-era code being retired

Holding area for v1 (synthetic-data era) artifacts during the v2-plan Phase-0 reset.

## Moved here (safe — zero live references)

- `readme_file/` — the 28 v1 guides. Superseded by `readmefile20/`. Near-identical name was a hazard.
- `src_nlp/` — was `src/nlp/` (`preprocessor.py`, `severity.py`, `symptoms.py`). Verified 0 imports
  outside its own directory; self-contained. Moved intact.

## NOT moved yet — still load-bearing (deferred, on purpose)

The review (2026-07-02, Condition 1) expected the entire v1 `src/` scaffold to move to `legacy/`.
That is **not currently safe**: since the review, live API routes were built on top of three v1
modules. Moving them now would break the running app. They stay in `src/` until their consuming
routes are refactored in the phase that owns them:

| v1 module | Still imported by (live) |
|---|---|
| `src/agents/` | `src/api/routes/agents.py`, `scripts/seed_agents.py`, `tests/test_agents.py` |
| `src/knowledge/` | `src/api/routes/{clusters,agents,quality,knowledge}.py` |
| `src/ml_runtime/` | `src/api/routes/ml_runtime.py`, `src/agents/*`, `scripts/demo_ml_plug_in.py`, tests |

**Action for later:** when Phases 1–8 replace these with the v2 modules (`src/ml/`, `src/ingestion/`,
`src/qubot/`), migrate the routes and then move the old modules here. Do not force-move before then.
