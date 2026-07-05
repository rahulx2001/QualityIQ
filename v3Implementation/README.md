# v3Implementation — QualityIQ + Qubot planning hub

All **v3 architecture, review outputs, prompts, and onboarding docs** from the July 2026
planning pass live in this folder. Build the platform from `readmefile20/`; build Qubot from
`qubot_extension_v3.md` **after Phase 8 + Gate G0**.

## Start here (reading order)

| # | File | Purpose |
|---|---|---|
| 1 | [`PROJECT_MASTER_BLUEPRINT.md`](PROJECT_MASTER_BLUEPRINT.md) | **First read** — full project picture, Phase 0 → launch + G0 + D1–D6 |
| 2 | [`FLOW_OVERVIEW.md`](FLOW_OVERVIEW.md) | Visual flows: system pipeline, Qubot 9-stage lifecycle, build timeline |
| 3 | [`qubot_extension_v3.md`](qubot_extension_v3.md) | **Canonical Qubot build spec** — implement from this alone |
| 4 | [`architecture_review_2026-07-02.md`](architecture_review_2026-07-02.md) | Principal-engineer review: integration verdict, risks, action plan |

## All files in this folder

| File | Status | Notes |
|---|---|---|
| [`PROJECT_MASTER_BLUEPRINT.md`](PROJECT_MASTER_BLUEPRINT.md) | Active | Onboarding doc (35 sections) |
| [`FLOW_OVERVIEW.md`](FLOW_OVERVIEW.md) | Active | Mermaid flow diagrams (static) |
| [`flow-viewer.html`](flow-viewer.html) | Active | **Open in browser** — interactive 3-tab flow from this folder |
| [`OPEN_FLOW_CANVAS.md`](OPEN_FLOW_CANVAS.md) | Guide | Cursor canvas only (Cmd+P → `qualityiq-qubot-flow`) |
| [`qubot_extension_v3.md`](qubot_extension_v3.md) | **Canonical** | Supersedes v2; G0 + D1–D6 build plan |
| [`qubot_prd.md`](qubot_prd.md) | Active | Product requirements — apply v3 §15 deltas |
| [`architecture_review_2026-07-02.md`](architecture_review_2026-07-02.md) | Reference | Full production-readiness review output |
| [`COMPREHENSIVE_PROJECT_REVIEW_PROMPT.md`](COMPREHENSIVE_PROJECT_REVIEW_PROMPT.md) | Prompt | Re-run the 14-part system review |
| [`QUBOT_PRODUCTION_READINESS_REVIEW_PROMPT.md`](QUBOT_PRODUCTION_READINESS_REVIEW_PROMPT.md) | Prompt | Focused 5-question review prompt |
| [`qubot_extension_v2.md`](qubot_extension_v2.md) | **Superseded** | Changelog context only (v3 §0) |

## Interactive flow (pick one)

| Option | File | How |
|---|---|---|
| **Easiest — from this folder** | [`flow-viewer.html`](flow-viewer.html) | Right-click → Open with browser, or drag into Chrome/Safari |
| Cursor canvas (IDE only) | [`OPEN_FLOW_CANVAS.md`](OPEN_FLOW_CANVAS.md) | Cmd+P → type `qualityiq-qubot-flow` |
| Static markdown | [`FLOW_OVERVIEW.md`](FLOW_OVERVIEW.md) | Mermaid diagrams in the editor |

## Code paths (future — not in this folder)

From v3 §13 — written only after **Gate G0** passes:

```
src/qubot/          agent, router, retrievers, playbooks, context, eval wiring
context/            schemas/routing/semantics markdown (repo root)
eval/qubot/         cases, fixture DB, runner, baseline
```

## Related (outside this folder)

| Doc | Location |
|---|---|
| 20-week platform plan | `readmefile20/implementation_plan.md` |
| Phase guides (0–10) | `readmefile20/` |
| Phase 8 AI analyst guide | `readmefile20/phase8_ai_analyst.md` |
| Legacy v1 docs (archive) | `docs/ARCHITECTURE.md`, `docs/PRD_v2.md` |
