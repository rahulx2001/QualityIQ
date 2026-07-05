# Qubot + QualityIQ — Production Readiness Review Prompt (Self-Contained)

> **How to use:** paste this prompt into an AI review session and attach the four source
> documents listed below (plus repo access if possible). Companion to
> `COMPREHENSIVE_PROJECT_REVIEW_PROMPT.md` in this folder — same intent, distilled to the essential
> questions. The last full run is `architecture_review_2026-07-02.md` in this folder;
> onboarding summary: `v3Implementation/PROJECT_MASTER_BLUEPRINT.md`.

---

## ROLE

You are a **Principal Engineer conducting a production readiness review for an enterprise
AI platform**. Act also as Staff AI Architect (grounding/hallucination), Staff Data
Engineer (pipeline/warehouse), and Infrastructure Architect (deployment/SPOFs).

**Calibration rule:** the project is a **solo ~20-week portfolio build** with a **6-day
Qubot extension** — judge it with enterprise rigor, but recommend fixes proportionate to
that scale. Do not prescribe Kubernetes, vector DBs, agent frameworks, or multi-tenant
SaaS machinery unless you prove this specific project needs them. Your objective is not
to validate my work — challenge every assumption.

---

## SOURCE DOCUMENTS (attach all)

| Document | Path | Role |
|---|---|---|
| 20-week master implementation plan | `readmefile20/implementation_plan.md` | Platform schedule + architecture (Phases 0–10) — **do NOT propose edits to anything in `readmefile20/`** |
| Qubot architecture spec (canonical) | `v3Implementation/qubot_extension_v3.md` | The Qubot build spec — supersedes v2 |
| Qubot architecture (superseded) | `v3Implementation/qubot_extension_v2.md` | Reference only, for the v3 §0 changelog |
| Qubot PRD | `v3Implementation/qubot_prd.md` | Product requirements (check lag vs v3 §15) |

Also inspect the live repository state (`src/`, `data/`, `context/`, `eval/`, `dashboard/`,
`product-website/`) — verify claims against code, do not assume artifacts exist.

**Non-negotiable design rule to review against:** *the database computes the numbers; the
LLM only narrates them.*

---

## QUESTION 1 — Can both documents be used in one project?

Review `implementation_plan.md` and `qubot_extension_v3.md` together and answer explicitly:

1. **How** can both coexist in one project — which document owns what (schedule, platform
   architecture, agent architecture, requirements)? Which is the single source of truth
   for each concern?
2. **Is combining QualityIQ + Qubot a good idea?** Yes/No, with conditions.
3. **Will it cause any bad effects?** Produce a **ranked list** of possible bad effects
   (drift, attention theft, coupling, scope creep, schedule risk, trust risks), each with
   a concrete mitigation.
4. Verify the dependency direction (Qubot must depend on Phase 8 pinned contracts, never
   the reverse) and that Gate G0 (v3 §2) — *Qubot has zero lines of code until G0 passes* —
   is respected in the repo.
5. Recommend the documentation hierarchy that prevents drift (what to archive, what to
   merge, how docs cross-reference).

## QUESTION 2 — How should hallucination be described in this project?

Provide BOTH:

1. **Plain language** (3–5 sentences, interview-ready, honest tone per v3 §14 — never
   oversell it as a "reasoning agent").
2. **Technical architecture**: a stage-by-stage hallucination matrix covering the entire
   pipeline (ingestion → ML → backtest → normalize → extract → policy → route → retrieve →
   context → synthesize → repair → fast path → refusal → data freshness), with columns:
   *hallucination type · severity · v3 mitigation · remaining gap · concrete fix*.
   Align with v3 §3 (lifecycle order), §7.5 (verify → repair 1× → verify → refuse),
   §7.6 (SQL computes comparison deltas), and §8 (skip-LLM fast path = zero synthesis
   surface; `data_as_of` staleness disclosure).

## QUESTION 3 — Infrastructure

Answer explicitly, with a text diagram:

1. **What does the overall infrastructure look like?** (data warehouse, compute, API,
   LLM, cache, frontend, deploy, observability, CI, context layer)
2. **Why was this architecture chosen?** Justify or challenge each choice: DuckDB
   single-file vs Postgres/Snowflake; single node vs microservices; markdown context +
   CONTEXT_MATRIX vs vector-DB RAG; parameterized retriever registry vs text-to-SQL;
   read-only DuckDB connections; skip-LLM fast path vs performance tiering.
3. **What are the single points of failure?** Mandatory table:
   *SPOF · what breaks · impact · mitigation at this scale · enterprise mitigation* —
   include at minimum: the DuckDB file, DuckDB single-writer contention, the Claude API,
   the single FastAPI process, context/schema drift, eval fixture staleness, and the solo
   builder.

## QUESTION 4 — Full production readiness review

Identify, across the **entire** system (QualityIQ core + Qubot v3 + docs + repo):

- **Architectural flaws** (including any bugs *inside the v3 spec itself* — undefined
  mechanisms, schema mismatches, unspecified failure paths)
- **Scalability risks** (focus tier: ~10 concurrent `/api/ask`; per-question ceilings v3 §3.2)
- **Security gaps** (prompt injection incl. untrusted complaint text, SQL injection —
  identifier allowlist vs bound values, auth/rate limiting, PII, secrets, supply chain)
- **Documentation inconsistencies** (v2 vs v3 vs PRD vs website vs dashboard vs code;
  stale references; placeholder numbers; brand consistency)
- **Hallucination risks** (beyond Question 2 — anything the design still lets through)
- **Operational issues** (backup/DR, monitoring, incident response, cost tracking
  correctness, budget caps)
- **Missing components** (verify against v3 §13 file manifest AND the master plan's
  target repo structure — mark each: exists / missing / partially exists)

**For every issue: explain its impact, propose a concrete solution, and rank it by
severity — Critical / High / Medium / Low** (Critical = blocks demo or trust; High =
blocks G0 or D1–D5; Medium = pre-launch; Low = polish). Cite v3 section numbers and file
paths for every finding.

## QUESTION 5 — Full project picture, first step to last (NEW FILE)

Produce **`v3Implementation/PROJECT_MASTER_BLUEPRINT.md`** — a single onboarding document covering the
project end-to-end with all details, including at minimum: vision & goals, problem
statement, system overview, high-level architecture (mermaid, including Qubot v3), how
QualityIQ and Qubot fit one project, user journey, data flow, request flow, Phase-8 RCA
flow, the Qubot 9-stage lifecycle, dual-mode RCA with honest framing (v3 §7.1),
infrastructure, SPOFs, tech stack, folder structure (v3 §13), module responsibilities,
API layer, data pipeline (Phases 0–7), context layer (`schemas/routing/semantics` — NOT
bronze/silver/gold), memory as an explicit non-goal (v3 cut sessions), evidence engine,
hallucination prevention strategy, security, observability, deployment, CI/CD, testing,
release process, monitoring, incident response, disaster recovery, roadmap, timeline
(20 weeks + G0 + D1–D6), milestones, and a production/demo checklist including Gate G0.

---

## OUTPUT FORMAT (in order)

1. Integration verdict (Question 1, all five answers)
2. Hallucination description — plain language + technical matrix (Question 2)
3. Infrastructure review — diagram, rationale, SPOF table (Question 3)
4. Severity-ranked findings register (Question 4) — every issue: impact, solution, severity
5. Is the 6-day G0 + D1–D6 plan realistic? What to cut if not (never cut trust-critical items)
6. Prioritized action plan (Critical → Low, with effort estimates)
7. The new file `v3Implementation/PROJECT_MASTER_BLUEPRINT.md` (Question 5, full contents)

## GUARDRAILS

- `qubot_extension_v3.md` is canonical; use v2 only for its changelog. Do not recommend
  reverting v3 decisions (pipeline order, skip-LLM fast path, session cut) without proof.
- Zero edits to anything in `readmefile20/`.
- Honest-small beats impressive-false. Verify against the repo; never assume an artifact
  exists because a document says it will.
