# PRD — Qubot for QualityIQ ("Ask Data" Analytics Agent)

| Field | Value |
|---|---|
| **Product** | QualityIQ — AI Product Quality Intelligence Platform |
| **Feature** | Qubot: plain-English analytics agent over NHTSA complaints + recalls |
| **Doc type** | Product Requirements Document (PRD) |
| **Status** | Draft v1 — approved for build *after Phase 8* |
| **Owner** | Rahul Kumar Singh |
| **Companion docs** | `qubot_extension_v3.md` (canonical architecture + build spec), `readmefile20/` (20-week build plan) |
| **Target release** | Phase 8+ (weeks 17–18), 6 working days max |
| **Hard constraints** | No edits to `readmefile20/`; no Slack/MCP/Kusto/Trino/Copilot Cloud; real NHTSA data only; "DB computes, LLM narrates" is non-negotiable |

---

## 1. Summary

Qubot is a thin, grounded analytics agent that lets a user ask the QualityIQ platform a question in plain English — *"what's spiking this month?"*, *"why did brakes spike before the Bolt recall?"*, *"what's our median lead time on recalls we caught?"* — and get back a **cited, verifiable answer** in seconds.

It routes each question to the right pre-built retriever (or a multi-step playbook) over `data/nhtsa.duckdb`, loads a curated context layer, has Claude narrate the retrieved numbers (never compute them), verifies every citation against the actual evidence, and returns a structured answer plus a shareable markdown report.

It **replaces** the toy `if/elif` keyword copilot currently stubbed in `src/api/main.py:177-215` and reuses the Phase 8 stack (`call_claude`, two-tier cache, cost ledger, `verify_citations`) so it adds capability without adding a new LLM/infra footprint.

---

## 2. Problem statement

**Today (without Qubot):**
- The platform's intelligence (anomalies, clusters, severity, backtest moat) is locked behind fixed dashboard views and a keyword-matching toy copilot that breaks on any phrasing it wasn't hardcoded for.
- Answering an ad-hoc question ("did airbag complaints rise on the 2024 Bolt before the recall?") requires writing SQL by hand — out of reach for the recruiter/PM/quality-analyst persona this product targets.
- A naive "LLM + database" chatbot would hallucinate numbers and invent complaint IDs, which destroys trust instantly in a quality/safety domain.

**The gap:** there is no way to ask the data *anything* and trust the answer.

**Why now:** Phases 0–8 produce the exact ingredients an analytics agent needs (clean tables, embeddings, clusters, the backtest moat, and a grounded Claude client). Qubot is the surface that turns those ingredients into a defensible "ask anything" product and a standout portfolio/interview story.

---

## 3. Goals & non-goals

### 3.1 Goals
1. **G1 — Trustworthy answers.** Every quantitative claim is computed by the database and traceable to a real ODI/recall ID; ≥95% citation-valid rate.
2. **G2 — Plain-English access.** A non-engineer can ask questions and get useful answers without knowing the schema; ≥85% routing accuracy.
3. **G3 — Investigative depth.** Support multi-step questions (spike → recall → theme → evidence), not just single lookups.
4. **G4 — Safety.** Refuse out-of-scope, PII, prediction, and opinion questions with a clear reason instead of guessing.
5. **G5 — Provable value.** Publish a context ON/OFF eval table proving context improves accuracy + speed.
6. **G6 — Explainability.** A beginner can explain every component end-to-end (no agent framework black boxes).

### 3.2 Non-goals
- Not a general chatbot or assistant; **not** multi-turn memory beyond one follow-up hop.
- **Not** a dashboard replacement — it's exploratory analytics alongside the dashboard.
- **No** text-to-SQL as the default path (sandboxed stretch only).
- **No** Slack/VS Code/MCP/Kusto/Trino/Copilot Cloud/federated context.
- **No** auth, multi-tenant, or streaming for v1.
- **Does not** replace the Phase 7 backtest as the project moat; Qubot is secondary.

---

## 4. Users & personas

| Persona | Need | How Qubot serves it |
|---|---|---|
| **Quality analyst (primary)** | Investigate emerging defects fast, with evidence | Plain-English questions → cited answers + markdown report |
| **Product/Eng manager** | Quick status ("what's spiking?") without SQL | Fast-path recency questions, weekly digest |
| **Interviewer/recruiter (meta-user)** | Judge depth of the build | Playbooks, refusal policy, eval table, observability all defensible |
| **Scheduler (non-human)** | Proactive monitoring | Weekly digest agent runs fixed playbooks, writes a briefing |

**Primary persona:** the quality analyst. All P0 requirements serve this persona first.

---

## 5. User stories

- **US1:** As an analyst, I ask *"what's spiking this month?"* and get the top emerging (component, model) pairs with counts and z-scores, each linking to real complaints. *(P0)*
- **US2:** As an analyst, I ask *"why did brakes spike before the Bolt recall?"* and get a narrative that walks spike → recall date → failure theme → sample complaints, fully cited. *(P0)*
- **US3:** As an analyst, I ask *"what's our median lead time on recalls we caught?"* and get the Phase-7 scoreboard rendered with a one-line gloss. *(P0)*
- **US4:** As an analyst, when I ask something out of scope (*"will the Model 3 be recalled next year?"*), the agent refuses clearly and suggests an in-scope question. *(P0)*
- **US5:** As an analyst, every answer is saved as a shareable markdown report I can drop into a case study. *(P1)*
- **US6:** As a manager, a weekly digest lands automatically summarizing what's spiking and which predicted recalls materialized. *(P2)*
- ~~**US7:** As an analyst, I can refine the last answer once (*"now filter that to 2024"*).~~ **CUT in v3 §12** — one-hop session follow-up was removed (stateful behavior on a stateless surface; see `qubot_extension_v3.md` §12).
- **US8:** As the builder, I can prove with a published table that the context layer makes answers measurably better. *(P1)*

---

## 6. Scope & requirements

### 6.1 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| **FR1** | Accept a natural-language question via `POST /api/ask` and a dashboard "Ask Data" omnibox. | P0 |
| **FR2** | Router classifies each question to a retrieval strategy or a multi-step playbook, plus a `depth` (fast/deep). | P0 |
| **FR3** | Extract entities (component, make, model, model_year, date_range, odi_number, recall_id) via regex + DB-derived gazetteers. | P0 |
| **FR4** | Five core retrievers over `data/nhtsa.duckdb`: `sql_aggregate`, `spikes_in_window`, `similar_complaints`, `cluster_themes`, `backtest_proof`. Each returns typed `Evidence` with `citable_ids`. | P0 |
| **FR5** | Load a curated context layer (`schemas/routing/semantics` markdown), filtered to the routed strategy. | P0 |
| **FR6** | Claude narrates retrieved numbers only; the prompt forbids arithmetic and requires citations. | P0 |
| **FR7** | Verify every cited ID against the evidence set; on failure, run one bounded repair pass, then refuse. | P0 |
| **FR8** | Refusal/fallback gate: refuse out-of-scope/PII/prediction/opinion; fall back to `sql_aggregate` for in-domain-but-unrouted questions. | P0 |
| **FR9** | Multi-step playbooks (≥3: spike_scan, spike_before_recall, lead_time_scoreboard) executed as ordered retriever chains. | P1 |
| **FR10** | Write a shareable markdown report per answer to `reports/qubot/`. | P1 |
| **FR11** | Emit per-question observability metrics (latency, cost, route, citation-valid, refused, repaired, cache-hit) via Phase-9 `metrics.py`. | P1 |
| **FR12** | Fast vs deep retrieval split by *trust* (does the question need an LLM?), not recency: fast-path questions render deterministically from plain SQL views with **zero synthesis surface**; deep-path questions narrate via Claude. | P1 |
| **FR13** | Offline eval harness: cases.yaml with difficulty tiers, N=3 trials, context ON/OFF, ship-gate thresholds, published table. | P1 |
| **FR14** | CI regression gate on PRs touching `context/**` or `src/qubot/**`. | P2 |
| **FR15** | Proactive weekly digest agent writing a briefing report. | P2 |
| ~~**FR16**~~ | ~~One-hop session follow-up to refine the previous answer.~~ **CUT in v3 §12** (no multi-turn session). | ~~P2~~ |
| **FR17** | Context lint (mini context agent) validating context files against schema. | P2 |

### 6.2 Non-functional requirements

| ID | Requirement | Target |
|---|---|---|
| **NFR1 — Latency** | p50 end-to-end answer time | ≤ 3s (fast path ≤ 1.5s) |
| **NFR2 — Cost** | Avg cost per question (with cache) | ≤ $0.02 |
| **NFR3 — Trust** | Citation-valid rate | ≥ 95% |
| **NFR4 — Routing** | Routing accuracy vs expected | ≥ 85% |
| **NFR5 — Answer accuracy** | Contains ground-truth-SQL result | ≥ 80% |
| **NFR6 — Refusal precision** | Must-refuse set correctly refused | ≥ 90% |
| **NFR7 — Explainability** | Every module explainable by a beginner | No agent frameworks; ≤ ~50 LOC/executor |
| **NFR8 — Reproducibility** | Eval reproduces from a clean clone | One command, offline-cached LLM |
| **NFR9 — Budget guard** | Hard stop when cost ledger nears cap | Reuse Phase-8 budget check |

---

## 7. Key design rule (non-negotiable)

> **The database computes the numbers; the LLM only narrates them.**

Claude never does arithmetic, never invents IDs, and never answers from outside knowledge. It receives retrieved rows + context and writes prose that cites the IDs it was given. A verifier enforces this after every generation. This single rule is the product's trust foundation and the headline interview talking point.

---

## 8. Architecture overview

Full diagram and box-by-box rationale live in `qubot_extension_v3.md`. Summary flow:

```
Question
  → normalize (length cap, unicode)
  → extract entities (deterministic; gazetteers) BEFORE policy
  → policy gate (entity-aware: refuse / fallback / clarify / proceed)
  → router (strategy · depth · params)
  → playbook executor  OR  single retriever   (over data/nhtsa.duckdb)
  → context loader (schemas/routing/semantics, strategy-filtered)
  → synthesize (Claude narrates) → verify citations → repair(1x) → refuse if still invalid
  → structured answer + markdown report
  → per-question metrics
```

> **Flow-order note (v3 B3 fix):** extraction runs **before** policy — the policy's refuse-vs-fallback and clarify decisions consume `Filters` (including `Filters.missing`). The v2 order (policy before extract) is a known bug and is superseded here.

**Reused (not rebuilt):** `src/ai/cache.py`, `src/ai/cost_ledger.py`, Phase-8 `call_claude`/`verify_citations`, Phase-9 `src/api/metrics.py`.

---

## 9. Data & dependencies

| Dependency | Source | Required by |
|---|---|---|
| `complaints`, `recalls` tables | Phase 1 ingestion | All retrievers |
| `weekly_anomalies` | Phase 3 | `spikes_in_window` |
| embeddings | Phase 4 | `similar_complaints` |
| `clusters`, `cluster_assignments` | Phase 5 | `cluster_themes` |
| `backtest_results` | Phase 7 (moat) | `backtest_proof` |
| `call_claude`, cache, cost ledger, `verify_citations` | Phase 8 | synthesis |
| `metrics.py` (Datadog), FastAPI app, dashboard | Phase 9 | observability, API, omnibox |

**Blocking dependency:** Phase 8 must ship before Qubot starts. Qubot does not introduce new external services.

---

## 10. Milestones & release plan

| Milestone | Scope | Effort | Exit score | Ship gate |
|---|---|---|---|---|
| **M0 — Base** | Context layer, 5 retrievers, rule router, synthesis+grounding, `/api/ask`, ON/OFF eval, omnibox | 3.0d | ~8.5 | Routing ≥80%, citations verified |
| **M1 — P0 hardening** | Param extraction, refusal gate, repair loop, report artifact, observability | 1.5d | ~9.3 | All NFR gates green |
| **M2 — P1 depth** | Playbooks (3), fast/deep split, multi-trial+tiers eval, published table | 1.0d | ~9.7 | Published ON/OFF table |
| **M3 — P2 polish** | CI gate + context lint, weekly digest, 1-hop session | 0.5d | ~10.0 | CI green on context PRs |

**Stop rule:** if time-boxed, ship at **M1** (production-honest 9.3). Never skip P0. Total ≤ 6 days.

---

## 11. Success metrics

**Launch (eval) metrics** — must pass ship gates in §6.2.

**Portfolio/interview metrics:**
- Published context ON/OFF table reproduces the "context = measurably better" claim on real data.
- Five new interview Q&As earned (see `qubot_extension_v3.md` §14).
- Live demo answers all 3 flagship questions (US1–US3) without a hallucinated citation.

**Operational metrics (post-launch, via Datadog):**
- `qubot.citation_valid_rate` ≥ 0.95 rolling 7d.
- `qubot.refused` rate sane (not refusing valid questions).
- `qubot.cost_usd` p95 within budget.

---

## 12. Risks & mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| LLM hallucinates a complaint ID | Trust collapse | Verify-then-repair-then-refuse loop (FR7) |
| Router misclassifies → wrong retriever | Wrong answer | Eval routing gate ≥85%; playbook-first matching; rule-based default |
| Context file malformed → silent degradation | Quiet accuracy loss | Context lint (FR17) + CI gate (FR14) |
| Scope creep into chatbot/agent framework | Loses explainability + budget | Guardrails in `qubot_extension_v3.md` §12; no multi-turn session |
| Cost runaway from repair retries | Budget overrun | Max 1 repair; reuse Phase-8 budget guard; cache-first |
| Phase 8 slips | Qubot can't start | Phase 8 is a hard, sequenced prerequisite; no parallel start |
| CI spends API budget | Cost + flaky CI | CI runs offline against cache/recorded responses (FR13/14) |

---

## 13. Open questions

| # | Question | Owner | Needed by |
|---|---|---|---|
| OQ1 | Confirm final table/column names post-Phase-7 (gazetteer source). | Builder | Start of M0 |
| OQ2 | Citation link format for reports (NHTSA URL pattern per ODI/recall). | Builder | M1 (report writer) |
| OQ3 | Digest schedule + delivery (commit a file vs open a PR). | Builder | M3 |
| OQ4 | Placeholder eval numbers → replace with real run before publishing. | Builder | M2 |

---

## 14. Out of scope (explicit)

Slack, VS Code plugin, Copilot Cloud, real MCP servers, Kusto/Trino, federated context agent, `gh agent-task`, vector DB (Pinecone/Chroma), LangChain/LangGraph, fine-tuning, multi-provider LLM abstraction, auth/multi-tenant/streaming, default text-to-SQL, multi-turn memory beyond one hop, auto-committing digests to `main` unreviewed.

(Rationale for each: `qubot_extension_v3.md` §12.)

---

## 15. Appendix — references

- **Architecture + build spec (canonical):** `qubot_extension_v3.md`
- **Build plan:** `readmefile20/` (Phases 0–10) — *do not edit*.
- **Code to reuse:** `src/ai/claude_client.py`, `src/data/warehouse.py` (patterns only until Phase 8 ships).
- **Code to replace:** toy copilot in `src/api/main.py:177-215`.

---

*End of PRD. Implementation spec and dependency-ordered checklist: see `qubot_extension_v3.md`.*
