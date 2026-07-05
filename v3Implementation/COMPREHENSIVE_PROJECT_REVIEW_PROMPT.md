# Comprehensive QualityIQ + Qubot — Architecture, Infrastructure & Production Readiness Review Prompt

> **How to use:** Attach this file plus the source documents listed below. Paste everything into an AI review session. The reviewer must NOT edit `readmefile20/` — but MAY create the new master blueprint file specified in Part 13.
>
> **Canonical Qubot spec:** `qubot_extension_v3.md` (supersedes `qubot_extension_v2.md`).

---

## ROLE

You are acting as:
- **Principal Engineer** (architecture & production readiness)
- **Staff AI Architect** (grounding, hallucination, agent design)
- **Staff Data Engineer** (pipeline, warehouse, reproducibility)
- **Infrastructure Architect** (right-sized deploy, SPOFs, observability)
- **Technical Documentation Lead** (doc hierarchy, drift prevention)

You have experience reviewing production AI platforms. **Do NOT default to enterprise theater** (Kubernetes, feature stores, multi-tenant SaaS, critic-agent farms) unless you prove this specific project needs it.

Your objective is **not to validate my work**. Challenge every assumption. Identify weaknesses. Recommend improvements proportionate to a **solo 20-week portfolio build** with a **6-day Qubot build** (G0 + D1–D6 per v3).

---

## PROJECT TRUTH (read before reviewing)

### What this project IS
**QualityIQ** — AI Product Quality Intelligence over **real NHTSA vehicle complaints + recalls**.

> *"This system reads real complaints, detects emerging failure patterns, finds root cause, and **proves** it works — it flagged real vehicle defects weeks before official government recalls."*

- **Primary moat:** Phase 7 backtest (lead time vs real recall dates)
- **Primary AI surface:** Phase 8 grounded RCA analyst (one cluster, cited)
- **Secondary AI surface:** Qubot "Ask Data" agent (ad-hoc questions, after Phase 8 + Gate G0)
- **Scale:** Single-node, single DuckDB, FastAPI, Docker deploy, demo + interview target
- **Timeline:** ~20 weeks (`readmefile20/`) + **G0 + D1–D6** Qubot build (`qubot_extension_v3.md`)

### What this project IS NOT
- Not GitHub-internal Qubot at enterprise scale (no Slack, MCP, Kusto, Trino by default)
- Not a multi-tenant SaaS launching next month to 10,000 users
- Not synthetic-ticket ML on fake data (v1 path deleted)
- Not a "reasoning agent" — v3 defines Qubot as a **grounded analytics workflow with an LLM narration step** (§7.1)

### Non-negotiable design rule
> **The database computes numbers; the LLM only narrates them.**

Every hallucination review must anchor to this rule and the citation model (ODI numbers, recall IDs).

### v3 design anchors (review against these — do not re-litigate v2)

| v3 concept | Where in spec | Review focus |
|---|---|---|
| **Gate G0** — schema freeze before any Qubot code | §2 | Tables exist? DESCRIBE frozen in `context/schemas/`? |
| **9-stage lifecycle** — extract → policy → plan → execute → context → synthesize → emit | §3 | Order load-bearing; v2 pipeline-order bug fixed |
| **`Plan` object** — audit artifact in every answer | §4.2 | Routing explainability, repair telemetry |
| **`QubotAnswer`** — the product contract | §4.4 | Includes `data_as_of`, `context_version`, full `Plan` |
| **Pinned contracts** — one `call_claude(tag=)`, one `grounding.py` verifier | §1 | No duplicate Phase-8 vs Qubot clients |
| **Context taxonomy** — `schemas/` / `routing/` / `semantics/` (not bronze/silver/gold) | §6 | Drift lint vs live DuckDB |
| **Fast path** — skip-LLM trust tier (not fake materialized views) | §8 | Zero hallucination surface for simple queries |
| **`spikes_in_window`** — renamed from `recent_spikes` | §5.2 | Historical playbook windows |
| **Retriever registry** + identifier allowlist + read-only conns | §5 | SQL injection surface |
| **Eval v3** — ≥60 cases, fixture DB, publish guard, over-refusal gate | §10 | CI offline vs live modes |
| **Session follow-up** | §12 | **CUT** — explicit non-goal in v3 |
| **Build plan** — G0 + D1–D6; D1–D5 nothing skippable | §11 | Realistic for solo builder? |

---

## SOURCE DOCUMENTS (attach all)

| Document | Path | Owns |
|---|---|---|
| **20-week master plan** | `readmefile20/implementation_plan.md` | Phases 0–10, ML pipeline, backtest moat, Phase 8 RCA, Phase 9 product, launch |
| **Qubot architecture (canonical)** | `qubot_extension_v3.md` | Full build spec: G0, schemas, 9-stage agent, playbooks, eval v3, D1–D6 |
| **Qubot architecture (superseded)** | `qubot_extension_v2.md` | Reference only — v3 §0 change log documents what v2 got wrong |
| **Qubot PRD** | `qubot_prd.md` | Product requirements — apply v3 §15 deltas during review if PRD lags v3 |

**Also reference (do not edit):** `readmefile20/00_INDEX.md`, individual phase guides, GitHub Qubot diagram (attached image if available).

**Hard constraint:** Do NOT propose edits to any file inside `readmefile20/`.

---

## CORE QUESTIONS YOU MUST ANSWER EXPLICITLY

Before Part 1, answer these four questions in a dedicated subsection called **"Integration Verdict"**:

1. **Can both documents live in one project?** (`implementation_plan.md` + `qubot_extension_v3.md`) — Yes/No + why
2. **Is combining QualityIQ + Qubot a good idea?** — Yes/No + conditions
3. **What bad effects could occur?** — ranked list with mitigations
4. **How should hallucination be described in this project?** — plain-language + technical architecture (align with v3 §3, §7.5, §8 — see Part 4)

---

# PART 1 — RELATIONSHIP BETWEEN BOTH DOCUMENTS

Review `implementation_plan.md` and **`qubot_extension_v3.md`** together.

Answer:

### 1.1 Coexistence
- Is maintaining both documents good engineering practice for this project?
- Should both exist simultaneously, be merged, or stay separate?
- What responsibilities should **each** document own?
- Which is single source of truth for **platform architecture** vs **Qubot agent architecture** vs **implementation schedule**?
- Is v3 correctly positioned as **secondary to Phase 7 moat** and **dependent on Phase 8**?

### 1.2 Drift prevention
- Will maintaining both create documentation drift? How?
- What information is duplicated across docs (including v2 vs v3 vs PRD)?
- What should be removed or archived (v2 superseded)?
- What is missing from both?
- How should they cross-reference each other?
- Does v3 §15 PRD delta list close the PRD gap?

### 1.3 Recommended documentation hierarchy
Propose a folder/doc structure an engineering team would use:

```
docs/
  PROJECT_MASTER_BLUEPRINT.md    ← START HERE
  qubot_eval.md                  ← live-run only (v3 publish guard §10.6)
v3Implementation/                  ← all v3 planning + review docs (see README.md)
  qubot_extension_v3.md          ← CANONICAL Qubot build spec
  qubot_prd.md
  architecture_review_YYYY-MM-DD.md
  COMPREHENSIVE_PROJECT_REVIEW_PROMPT.md
  QUBOT_PRODUCTION_READINESS_REVIEW_PROMPT.md
  qubot_extension_v2.md          ← superseded
readmefile20/                    ← immutable learning roadmap
```

Explain what belongs where and what a new engineer reads first.

### 1.4 Integration map
Produce a table mapping **every Phase 0–10 artifact** to **Qubot dependency**:

| Phase | Artifact | Required for Qubot? | How Qubot uses it (v3) |
|---|---|---|---|
| 0–2 | DuckDB + EDA | Yes (G0) | `context/schemas/` from frozen DESCRIBE |
| 3 | weekly_anomalies | Yes | `spikes_in_window` retriever |
| 4 | embeddings | Yes | `similar_complaints` retriever |
| 5 | clusters | Yes | `cluster_themes` retriever |
| 6 | severity | Optional | context semantics only |
| 7 | backtest_results | Yes (moat) | `backtest_proof` retriever + scoreboard playbook |
| 8 | analyst + cache + ledger | **Blocker** | `call_claude(tag=)`, `grounding.verify_citations` |
| 9 | API + metrics + auth | Yes | `/api/ask`, Datadog metrics, inherited rate limit |
| 10 | launch | N/A | case study cites Qubot eval table |

State clearly: **Qubot has zero lines of code until Gate G0 passes (v3 §2).**

---

# PART 2 — COMPLETE ARCHITECTURE REVIEW

Review the **combined system** (QualityIQ core + Qubot v3) as one product with two AI surfaces.

### 2.1 Evaluate
- System architecture (ingestion → ML → backtest → RCA → product → Qubot)
- v3 **9-stage request lifecycle** (§3): normalize → extract → policy → route → plan → execute → context → synthesize → emit
- Component/module boundaries (`src/ingestion`, `src/ml`, `src/backtest`, `src/ai`, `src/qubot`, `src/api`)
- Layer separation (data / ML / intelligence / product / agent)
- Dependency direction (Qubot → Phase 8 pinned contracts; no circular deps)
- Data flow, request flow
- Clean architecture at solo-builder depth
- Extensibility via retriever registry (§5.1) without agent frameworks

### 2.2 Identify
- Architectural flaws remaining in v3 (if any)
- Tight coupling (Qubot ↔ Phase 8 — is `grounding.py` shared correctly?)
- Hidden dependencies (G0 assumptions, fixture DB, `require_api_key`)
- Over-engineering (bind DSL, 60 eval cases in 6 days?)
- Under-engineering (gaps v3 missed)
- Missing abstractions — v3 specifies `Plan`, `Evidence`, `QubotAnswer`; verify completeness
- Missing APIs (`POST /api/ask` replacing toy copilot)

### 2.3 GitHub Qubot diagram fidelity (if image attached)
Box-by-box: Users, Surfaces, Agent, Context Layer, Context Agent, Eval, Trino/Kusto analogues.

For each box, map to **v3 translation** and judge:
- Principle captured?
- Collapse justified (MCP → Python, Kusto/Trino → fast/skip-LLM vs deep)?
- Remaining gap?

Pay special attention to v3 §7.1 honest framing: workflow + narration, not "reasoning agent."

---

# PART 3 — INFRASTRUCTURE REVIEW

Answer explicitly:

> **What does the overall infrastructure look like?**
> **Why was this architecture chosen?**
> **What are the single points of failure?**

### 3.1 Actual proposed infrastructure (review THIS, not generic cloud)

| Layer | Component | Purpose |
|---|---|---|
| Data | `data/nhtsa.duckdb` | Single warehouse — complaints, recalls, anomalies, clusters, backtest, cache, cost ledger |
| Eval fixture | `eval/qubot/fixtures/eval.duckdb` | Offline CI (~5k rows, v3 §10.1) |
| Compute | Python processes | Ingestion, ML, backtest, FastAPI |
| API | FastAPI (`src/api/`) | REST including `POST /api/ask` (inherits auth + rate limit, v3 §3.1) |
| AI | Claude API | Phase 8 RCA + Qubot synthesis (`tag=` attribution) |
| Cache | DuckDB hash cache + Anthropic prompt cache | Cost + latency |
| Frontend | React dashboard + product website | Demo surfaces |
| Deploy | Docker compose | Phase 9 |
| Observability | Sentry + Datadog | Per-question Qubot metrics (v3 §9.3) |
| CI | GitHub Actions | `context_lint` → offline eval → gates (v3 §10.5) |
| Context | Git markdown `context/schemas|routing|semantics/` | Versioned resources + drift lint |

Draw this as a **text diagram** in your output.

### 3.2 Why this architecture (justify or challenge)
- DuckDB single-file vs Postgres/Snowflake
- Single-node vs microservices
- Markdown context + CONTEXT_MATRIX (v3 §6.3) vs vector DB RAG
- Parameterized retriever registry vs text-to-SQL
- Read-only DuckDB connections for Qubot (v3 §5.3)
- Fast path skip-LLM (v3 §8) vs performance-tiering theater

### 3.3 Review checklist (portfolio/demo scale)
Compute, storage, cache, queues, auth, secrets, deploy, CI/CD, monitoring, backup/DR — mark needed vs overkill.

### 3.4 Single points of failure (mandatory table)

| SPOF | What breaks | Impact | Mitigation at this scale | Enterprise mitigation |
|---|---|---|---|---|
| `nhtsa.duckdb` file | | | | |
| Claude API | | | | |
| Single FastAPI process | | | | |
| Context/schema drift | | | v3 drift lint | |
| Fixture DB stale vs prod schema | | | | |
| … | | | | |

### 3.5 Alternatives & trade-offs
Compare alternatives for: warehouse, agent orchestration, context storage, eval strategy (live vs offline).

---

# PART 4 — AI & HALLUCINATION REVIEW (CRITICAL)

Align with **v3 §3, §7.4, §7.5, §8** — not the v2 pipeline order.

### 4.1 Where can hallucination occur? (mandatory matrix)

For **every stage** in Phase 8 RCA and Qubot v3:

| Stage | Component | Hallucination type | Severity | v3 mitigation | Gap | Fix |
|---|---|---|---|---|---|---|
| Ingestion | bad data | wrong facts in DB | | | | |
| ML | wrong spike | false alert | | | | |
| Backtest | overclaim | false lead time | | | | |
| normalize | garbage input | | | length cap | | |
| extract.py | wrong entity | wrong vehicle | | gazetteers + `Filters.missing` | | |
| policy.py | wrong refuse/fallback | trust collapse | | entity-aware policy (§7.4) | | |
| router | playbook collision | wrong investigation | | specificity scoring (§7.3) | | |
| retriever | SQL bug / wrong rows | wrong numbers | | registry + allowlist + read_only | | |
| LLM synthesis | invented number | numeric hallucination | | "DB computes" + comparison mode SQL deltas (§7.6) | | |
| LLM synthesis | invented ODI ID | citation hallucination | | `grounding.verify_citations` | | |
| repair loop | amplified error | worse second pass | | 1× bounded + RepairRecord telemetry | | |
| fast path | (skipped) | N/A | | skip-LLM — zero synthesis surface (§8) | | |
| refusal gap | PII/prediction answered | trust collapse | | `refusal_policy.md` + eval refuse tier | | |
| context drift | stale schema in context | silent wrong answers | | context_lint drift check (§6.4) | | |
| stale data | old ingest | lie of omission | | `data_as_of` on every answer (§8.3) | | |

### 4.2 What to include vs skip at this scale

Mark **INCLUDE / SKIP / DEFER** for v3 and challenge any v3 choice:

- Evidence engine (`Evidence` + `citable_ids` + `sql` audit field)
- RAG (markdown context — describe accurately; token cap 3k)
- Knowledge graph (`src/knowledge/queries.py`)
- Vector DB vs Phase-4 embeddings in DuckDB/npz
- **Memory / session** — v3 **CUT** session.py; confirm this is correct
- Rule engine (`policy.py` + `refusal_policy.md`)
- Verifier (`grounding.py` — shared Phase 8 + Qubot)
- Structured outputs (`QubotAnswer`, JSON parse)
- Retriever registry as "tool calling"
- Audit trail (`Plan` embedded in answer + markdown report)
- Hallucination scoring (citation-valid rate, repair telemetry metrics)
- Critic/reflection agents — skip?
- Human-in-the-loop — defer?

### 4.3 Ideal hallucination prevention pipeline (validate or improve v3)

Review v3's pipeline and produce an updated text diagram if needed:

```
Question
  → normalize (length cap)
  → extract (deterministic — BEFORE policy)
  → policy (entity-aware refuse / fallback / clarify / proceed)
  → route + plan (Plan object built BEFORE execute)
  → execute retrievers (read_only, validated params, registry)
  → context pack (CONTEXT_MATRIX, versioned, token-capped)
  → synthesize OR fast-path skip-LLM (§8)
  → verify_citations → repair(1×) → verify → refuse
  → emit QubotAnswer + report + metrics (data_as_of, context_version)
```

Provide **interview-ready plain language** (3–5 sentences) — use v3 §14 tone (honest, not overselling "AI agent").

### 4.4 Hallucination strategy text for blueprint
Write subsection text for `PROJECT_MASTER_BLUEPRINT.md` §22 — ready to paste, aligned with v3.

---

# PART 5 — ROOT CAUSE ANALYSIS REVIEW

Two RCA modes — review boundary per v3:

| Mode | When | Component |
|---|---|---|
| **Deep RCA** | Known cluster | Phase 8 `src/ai/analyst.py` + shared `grounding.py` |
| **Ad-hoc investigation** | Investigative questions | Qubot playbooks (`spike_before_recall`, etc.) |

Evaluate v3 §7.1 framing: LLM narrates; reasoning in auditable code/playbooks.

Review: evidence collection, hypothesis handling, explainability, false pos/neg, user-facing boundary.

---

# PART 6 — SECURITY REVIEW

Include v3-specific surfaces:
- Prompt injection via `/api/ask`
- SQL injection — **identifier allowlist** (§5.4) vs bound parameters
- Read-only DuckDB connections (§5.3)
- Inherited API key + slowapi rate limit (§3.1)
- PII in complaint text → refusal policy
- Secret management, demo auth, supply chain

---

# PART 7 — SCALABILITY REVIEW

Tiers: 1 · 10 · 100 · 1K · 10K · 100K · 1M — focus on **10 concurrent `/api/ask`** and DuckDB read-only contention (v3 §5.3).

Per-question ceilings (v3 §3.2): max 2 LLM calls, 5 playbook steps, daily budget cap.

---

# PART 8 — PERFORMANCE REVIEW

Validate v3 NFR gates:
- p50 ≤ 3s deep; fast path ≤ 1.5s (§10.4)
- Fast path $0.00 synthesis cost (§8)
- Cache hit rate, token costs via `tag=` ledger
- Eval fixture DB size vs full warehouse

---

# PART 9 — MISSING COMPONENTS

Do NOT assume existence — verify against v3 §13 file manifest and repo.

Mark: **NEEDED FOR DEMO / INTERVIEW / REAL SAAS / NOT NEEDED / SPECIFIED IN V3**.

Pay special attention to v3 items that may not exist in repo yet:
- `src/ai/grounding.py`
- Gate G0 artifacts in `context/schemas/`
- `eval/qubot/fixtures/eval.duckdb`
- `eval/qubot/baseline.json` with `context_version`
- `.github/workflows/qubot_eval.yml`

---

# PART 10 — DOCUMENTATION REVIEW

Review: `readmefile20/`, `qubot_extension_v3.md`, `qubot_extension_v2.md` (superseded), `qubot_prd.md` (lag vs v3 §15), website, dashboard.

Flag:
- v2 references still in website/dashboard (bronze/silver/gold, `recent_spikes`, session follow-up)
- PRD FR16 session — cut in v3
- Placeholder eval numbers (v3 publish guard §10.6)
- Brand/number inconsistencies

---

# PART 11 — RISK ASSESSMENT

Risk matrix: architectural, AI/hallucination, infrastructure, operational, documentation, **6-day schedule risk**, scope creep.

Include v3-specific risks: G0 never passes, D5 eval overload, bind DSL complexity, fixture drift.

---

# PART 12 — PRODUCTION READINESS ASSESSMENT

Score separately: **(A) demo/interview** vs **(B) enterprise SaaS**.

| Category | Demo/Interview | Enterprise |
|---|---|---|
| Production readiness | | |
| Operational readiness | | |
| AI / trust readiness | | |
| Infrastructure readiness | | |
| Documentation readiness | | |
| Deployment readiness | | |
| Hallucination prevention (v3 design) | | |
| Qubot v3 spec completeness | | |
| Combined QualityIQ + Qubot story | | |

**Three approval decisions:**
1. Start Qubot after Phase 8 + G0?
2. Demo to recruiters?
3. Enterprise SaaS launch?

---

# PART 13 — GENERATE NEW MASTER BLUEPRINT FILE (MANDATORY OUTPUT)

**Path:** `v3Implementation/PROJECT_MASTER_BLUEPRINT.md`

Single onboarding doc — first step to last. **Align with v3**, not v2.

### Required sections (all mandatory):

1. Vision and Goals
2. Problem Statement
3. System Overview
4. High-Level Architecture (mermaid — include Qubot v3)
5. **QualityIQ vs Qubot — how they fit one project**
6. User Journey
7. Data Flow
8. Service / Request Flow
9. AI Reasoning Flow (Phase 8 RCA)
10. **Qubot v3 Agent Flow** (9-stage lifecycle §3)
11. RCA Workflow (dual mode + honest framing §7.1)
12. Infrastructure Architecture
13. Single Points of Failure
14. Technology Stack
15. Folder Structure (v3 §13 manifest)
16. Module Responsibilities
17. API Layer (`POST /api/ask`, auth inherited)
18. Data Pipeline (Phases 0–7)
19. **Knowledge / Context Layer** (`schemas/` / `routing/` / `semantics/` — NOT bronze/silver/gold)
20. **Memory Layer** — v3 cut session; state explicitly as non-goal
21. Evidence Engine (registry + `Evidence` schema §4.3)
22. Hallucination Prevention Strategy (Part 4.4)
23. Security Architecture
24. Observability (v3 §9.3 metric list)
25. Deployment Strategy
26. CI/CD Pipeline (lint → offline eval → gates §10.5)
27. Testing Strategy (backtest repro + eval live/offline modes)
28. Release Process
29. Production Monitoring
30. Incident Response (minimum viable)
31. Disaster Recovery (minimum viable)
32. Future Roadmap (6mo / 1yr)
33. Development Timeline (20 weeks + G0 + D1–D6)
34. Engineering Milestones
35. Production / Demo Checklist (include G0 gate)

---

# PART 14 — DELIVERABLES (OUTPUT FORMAT)

1. **Integration Verdict** (four core questions)
2. Executive Summary (≤12 bullets)
3. Architecture Review (validate v3 9-stage lifecycle + Plan object)
4. Infrastructure Review (text diagram + SPOF table)
5. AI & Hallucination Review (matrix + pipeline + plain language)
6. RCA Review
7. Security Review (include identifier allowlist)
8. Scalability Review
9. Performance Review (v3 latency gates)
10. Documentation Review (v2 vs v3 vs PRD drift)
11. Missing Components Report
12. Risk Matrix
13. Production Readiness Scorecard
14. Recommended Documentation Structure
15. Recommended Infrastructure Diagram
16. Recommended AI Reasoning Pipeline
17. Recommended Hallucination Prevention Pipeline
18. **v3-specific review:** Is the 6-day D1–D6 plan realistic? What to cut if not?
19. Prioritized Action Plan (Critical / High / Medium / Low + effort)
20. **`v3Implementation/PROJECT_MASTER_BLUEPRINT.md`** (full contents)

---

# REVIEW GUIDELINES

- Review **`qubot_extension_v3.md` as canonical** — use v2 only to see what was fixed (v3 §0 changelog).
- Be brutally honest; score against portfolio + interview goals.
- Cite v3 section numbers and file paths for every finding.
- Severity: Critical = blocks demo/trust; High = blocks G0 or D1–D5; Medium = pre-launch; Low = polish.
- Honest-small beats impressive-false.
- Do not recommend reverting v3 fixes (pipeline order, skip-LLM fast path, session cut) without strong proof.

---

# EXPLICIT OUT OF SCOPE

- Kubernetes / service mesh
- Pinecone / Chroma
- LangChain / LangGraph
- Real MCP / Slack / Kusto / Trino
- Multi-tenant RBAC
- Feature store / model registry
- Text-to-SQL as default
- Fine-tuning / second LLM provider
- **Session follow-up** (v3 explicit cut — do not re-add)
- Edits to `readmefile20/`

---

# ATTACHMENTS CHECKLIST

Before starting, confirm you have read:
- [ ] `readmefile20/implementation_plan.md`
- [ ] **`qubot_extension_v3.md`** (canonical)
- [ ] `qubot_extension_v2.md` (superseded — optional, for changelog context)
- [ ] `qubot_prd.md` (check lag vs v3 §15)
- [ ] GitHub Qubot architecture diagram (image) — recommended
- [ ] Current repo state under `src/` (G0 readiness)

---

# START

Begin with **Integration Verdict** (four core questions), then Part 1 → Part 14. End by writing `v3Implementation/PROJECT_MASTER_BLUEPRINT.md` aligned with **v3**, not v2.
