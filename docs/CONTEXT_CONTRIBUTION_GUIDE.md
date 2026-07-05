# Context contribution guide

Qubot treats `context/` as a versioned artifact. The database computes numbers; context
teaches the router, retrievers, policy gate, and narrator what those numbers mean. Every
answer stamps a `context_version` so eval regressions are attributable.

## What belongs where

### `context/schemas/`

One markdown file per DuckDB table (`complaints.md`, `recalls.md`, …). Each file documents:

- **grain**, **primary_key**, **date_column**
- Row counts and `data_as_of`
- A verbatim `DESCRIBE` block matching `information_schema`

Schema files are never truncated from context packs. CI drift-checks declared columns against
the live database.

### `context/routing/`

Routing context shapes extraction and playbook behavior:

| File | Purpose |
|------|---------|
| `entities.md` | Gazetteers and synonym maps for makes, models, components |
| `mandatory_filters.md` | Unconditional retriever rules (date floors, spike thresholds) |
| `join_keys.md` | How tables join for multi-step playbooks |
| `example_questions.md` | Example question → route_id mappings for lint |
| `retriever_outputs.md` | Optional shape notes for retriever outputs |

### `context/semantics/`

Semantic context for narration and policy:

| File | Purpose |
|------|---------|
| `metric_definitions.md` | Formula-shaped metric definitions (`name = expr`) |
| `domain_glossary.md` | Plain-language terms tied to schema columns |
| `caveats.md` | Data limitations the narrator must disclose |
| `refusal_policy.md` | Scope rules consumed by `policy.py` |

Templates live in `context/templates/`.

## Required headings

`python -m src.qubot.context_lint` enforces headings per file type. See
`src/qubot/context_lint.py` (`_REQUIRED_HEADINGS`) for the authoritative list.

## Context hashes and `context_version`

Each context file is loaded as a `ContextResource` with a SHA-256 of its content. The pack
`context_version` is SHA-256 over the sorted resource hashes (`src/qubot/context.py`).
Any edit to any included file changes `context_version` on the next answer.

## When `context_version` changes

- Editing any file referenced by `CONTEXT_MATRIX` or `ROUTE_TABLES`
- Adding/removing a route entry in `CONTEXT_MATRIX`
- Schema drift after a DB rebuild (if `refresh-g0` rewrites schema files)

Record the new version in eval baselines after intentional changes.

## Lint

```bash
make context-check
# or
QUBOT_DB=eval/qubot/fixtures/eval.duckdb python -m src.qubot.context_lint
```

Lint checks: required folders/files, non-empty files, size limits, headings, column drift,
metric formula shape, matrix file references, and retriever coverage.

## Offline eval after a context change

```bash
make eval-offline-full
```

This runs N=3 offline eval, context ON/OFF ablation, gate check, and publishes the offline
CI table to `docs/qubot_eval.md`.

## Interpreting regressions

1. Compare `context_version` in `offline_latest.json` vs `baseline.json`.
2. If gates fail, inspect `_per_tier_routing` for which route tier dropped.
3. Run context ablation (`offline_context_ablation.json`) — large ON/OFF gaps suggest
   narration/context coupling; routing-only drops suggest routing or policy edits.
4. Zero-drop regression gates compare metrics to baseline; a deliberate behavior change
   requires updating `baseline.json` via `make baseline`.

## Adding a new route to `CONTEXT_MATRIX`

1. Add the retriever or playbook route id to `CONTEXT_MATRIX` in `src/qubot/context.py`.
2. Add touched tables to `ROUTE_TABLES` (schema files auto-included).
3. Create or extend routing/semantic markdown as needed.
4. Add an example line to `routing/example_questions.md` if user-facing.
5. Run `make context-check` then `make eval-offline-full`.
6. If metrics are acceptable, `make baseline` to pin the new context version.