# Qubot-for-QualityIQ — Upgrade Analysis (8.5 → 10/10)

> **SUPERSEDED by [`qubot_extension_v3.md`](qubot_extension_v3.md)** — kept for the v3 §0 change log only. Do not build from this file.

> Audit + upgrade plan for the approved **Qubot-for-QualityIQ: Architecture & 3-Day Build Plan**.
> Goal: reach 10/10 without copying GitHub's enterprise stack (no Slack, MCP, Kusto/Trino, Copilot Cloud).
> Scope: **base 3 days + max 3 upgrade days = 6 days total**, built *after* Phase 8, all new files, zero edits to `readmefile20/`.

---

## Assumptions (stated, not asked)

1. **Tables exist after Phase 7/8** in `data/nhtsa.duckdb`: `complaints`, `recalls`, `weekly_anomalies`, `clusters`, `cluster_assignments`, `backtest_results`, plus `rca_reports`, `ai_cache`, `cost_ledger`.
2. **Phase 8 ships** `src/ai/analyst.py`, `src/ai/cache.py`, `src/ai/cost_ledger.py` with `call_claude(...)` (two-tier cache) and `verify_citations(report, shown_ids)`.
3. **Phase 9 ships** `src/api/metrics.py` with a Datadog `send_metric(name, value)` (fire-and-forget HTTP). Qubot reuses it — no new observability stack.
4. **Citation unit** = `odi_number` for complaints, `recall_id` (NHTSA campaign no.) for recalls.
5. **Single-user, single-node, real NHTSA only.** No synthetic `tickets` in the v2 path.
6. **Non-negotiable rule:** the database computes numbers; the LLM only narrates them.
7. The **backtest (Phase 7) stays the moat**; Qubot is the secondary "ask anything" surface.

---

## 1. Scorecard — current vs target

| Category | Current | Target | Why the gap |
|---|---:|---:|---|
| Architecture correctness | 9.0 | 10 | Linear pipeline can't do multi-step investigations; no fast/deep tiering |
| Qubot diagram fidelity | 8.5 | 10 | Missing context-agent (eval gate), proactive agent, report artifact |
| Article lesson capture | 8.5 | 10 | No markdown-report artifact, no thread iteration, no Kusto/Trino analogue |
| Portfolio / interview value | 9.0 | 10 | Strong already; playbooks + proactive digest push it over |
| Executability for beginner | 9.5 | 9.5 | Hold the line — upgrades must not become un-explainable |
| "Groundbreaking AI agent" story | 7.5 | 10 | Today it's a smart router; playbooks + proactive digest make it an *agent* |
| Production discipline | 7.5 | 10 | No refusal policy, no repair loop, no per-question observability, no CI gate |
| **Overall** | **~8.5** | **~9.9** | Closeable in **+3 days** with the 12 upgrades below |

The two categories dragging the score are **agent story (7.5)** and **production discipline (7.5)**. Eight of the twelve upgrades target exactly those.

---

## 2. Gap matrix — box by box (GitHub diagram → your 10/10)

| Diagram box | Current design has | Missing for 10/10 | Minimal upgrade (file · effort) | Keep skipping |
|---|---|---|---|---|
| **Users** | Single analyst persona | A *scheduled* non-human "user" (proactive trigger) | `digest.py` cron caller · 0.25d | Real auth, multi-tenant |
| **Interfaces** | Omnibox + `POST /api/ask` | CLI + markdown report artifact + 1-step follow-up | `src/qubot/cli.py`, `report_writer.py`, `session.py` · 0.5d | Slack, VS Code, streaming |
| **Qubot Agent** | Linear route→retrieve→synthesize | Multi-step **playbooks**, **refusal gate**, **repair loop** | `playbooks.py`, `policy.py`, upgrade `synthesize.py` · 1.0d | LangChain/LangGraph |
| **Context Layer** | bronze/silver/gold markdown | `silver/entities.md` gazetteers; lint schema | `context_lint.py` + new md · 0.5d | Federated multi-repo |
| **GH MCP Server** | `context.py` loader | Nothing (correct collapse) | — | MCP entirely |
| **Trino / Kusto engines** | One DuckDB, 5 retrievers | **Fast vs deep split** (materialized recent views) | `views.sql` + router `depth` · 0.5d | Two real engines, MCP |
| **Context Agent + Eval** | `eval/qubot/` ON/OFF planned | Mini context agent (lint+eval gate), multi-trial, CI, published table | `context_lint.py`, upgrade `eval/qubot/*`, `.github/workflows/qubot_eval.yml` · 0.75d | `gh agent-task`, cloud trials |
| **Observability** (implied) | None per question | Per-question Datadog metrics + structured log | reuse `src/api/metrics.py` in `agent.py` · 0.25d | Custom APM, tracing infra |

**Total upgrade effort ≈ 3.0 days** on top of the base 3. Within budget.

---

## 3. The 12 thinking upgrades

Priority key: **P0** = required for 10/10 floor, **P1** = should, **P2** = nice. Score impact is additive toward the ~1.4 gap.

### U1 — Multi-step investigation playbooks · P0 · +0.30 · 0.75d
**Problem:** A linear `route→retrieve→synthesize` cannot answer "*why* did brakes spike before the Bolt recall?" — that needs spike detection **then** backtest lookup **then** evidence sampling. Today's design is a smart lookup, not an investigator.
**Solution:** Declarative **playbooks** — YAML files defining ordered steps, each calling a retriever and passing outputs forward. The agent gains a `playbooks.py` executor; the router can resolve a question to a *playbook* instead of a single strategy.
**Files:** `src/qubot/playbooks.py` (executor), `src/qubot/playbooks/*.yaml` (definitions).
**Spec:**
```python
# src/qubot/playbooks.py
class Step(BaseModel):
    id: str
    retriever: str
    params: dict = {}
    params_from: str | None = None     # pull params from a prior step's output

class Playbook(BaseModel):
    id: str
    trigger_keywords: list[str]
    steps: list[Step]
    synthesis: Literal["narrative", "table", "comparison"]
    max_evidence: int = 25

def run_playbook(pb: Playbook, params: dict) -> list[Evidence]:
    """Execute steps in order; later steps may consume earlier outputs.
    Returns the evidence chain (all citable_ids merged for verification)."""
```
(Full YAML examples in §5.)

### U2 — Mini context agent: lint + eval gate · P2 · +0.10 · 0.5d
**Problem:** GitHub's context agent normalizes/validates contributions; we hand-waved "manual templates," so a malformed context file silently degrades answers.
**Solution:** A **local** stand-in (not federated): `context_lint.py` validates every `context/**/*.md` against the template schema (required headings, table grain, PK, date column), then triggers the eval. Run via `make context-check`. This *is* the "context as a first-class artifact" lesson, solo-scale.
**Files:** `src/qubot/context_lint.py`.
**Spec:**
```python
def lint_context() -> list[str]:
    """Return a list of violations. Empty = pass.
    Checks: bronze files have grain/primary_key/date_column/columns;
    silver example_questions map to a known strategy; gold metric_definitions
    are formula-shaped (`<name> = <expr>`)."""
```

### U3 — Markdown report artifact per answer · P0 · +0.10 · 0.25d
**Problem:** GitHub stores every result as a shareable markdown PR. We return JSON only — no artifact for the case study or for "share this finding."
**Solution:** Every answer also writes `reports/qubot/{YYYYMMDD-HHMM}_{slug}.md` with question, answer, evidence table, verified citations (as links), strategy/playbook used, cost, and timestamp.
**Files:** `src/qubot/report_writer.py`.
**Spec:**
```python
def write_report(ans: QubotAnswer, evidence: list[Evidence]) -> Path:
    """Render a self-contained markdown report. Citations become
    `[ODI 11412345](…/complaints/11412345)` links. Returns the path."""
```

### U4 — Proactive weekly digest agent · P2 · +0.15 · 0.25d
**Problem:** "No proactive/self-running agent" — the design is purely reactive, weakening the *agent* story.
**Solution:** `digest.py` runs a fixed playbook set weekly ("what's spiking?", "any recall we predicted land this week?", "new clusters > N"), writes `reports/qubot/digest_{week}.md`, and (optional) opens it as a commit. Triggered by a GitHub Action schedule. This is the honest, defensible "agent does work on its own" feature.
**Files:** `src/qubot/digest.py`, `.github/workflows/weekly_digest.yml`.

### U5 — Fast vs deep retrieval split · P1 · +0.10 · 0.5d
**Problem:** The article's core engineering lesson — Kusto (fast/recent) vs Trino (deep/historical) — is absent. Single DuckDB, but the *principle* (match query profile to question) still applies.
**Solution:** Two query profiles over one DB:
- **Fast path:** pre-materialized recent views (`v_recent_90d_*`) + answer simple recency/count questions, *cache-first, sometimes no LLM at all*.
- **Deep path:** full-history scans + playbook + LLM synthesis.
Router emits `depth: fast|deep` from a complexity heuristic (recency words + single metric → fast).
**Files:** `src/qubot/views.sql` (materialized views), router upgrade.
**Interview line:** *"I learned why GitHub split engines and applied the principle — two query profiles, not two clusters — because my scale is one node."*

### U6 — Session follow-up (1 hop) · P2 · +0.10 · 0.25d
**Problem:** No thread iteration ("now filter that to 2024").
**Solution:** A minimal session store (`qubot_sessions` DuckDB table or in-memory dict) keyed by `session_id`, holding the last `Plan` + params. A follow-up merges new params into the prior plan. **Hard cap: one prior turn** — this is not a chatbot.
**Files:** `src/qubot/session.py`; `/api/ask` accepts optional `session_id`.

### U7 — Router param extraction spec · P0 · +0.15 · 0.5d
**Problem:** `_extract_filters` / `_extract_anchor` were named but undefined — the biggest "it won't actually run" hole.
**Solution:** Deterministic extraction = regex + **gazetteers** (distinct makes/models/components pulled from the DB at startup) + synonym map, with an optional single LLM fallback for messy phrasing. (Full spec + 10-example table in §6.)
**Files:** `src/qubot/extract.py`, `context/silver/entities.md`.

### U8 — Refusal / out-of-scope policy · P0 · +0.15 · 0.25d
**Problem:** With no refusal gate, the agent will confidently answer PII, future-prediction, brand-opinion, and out-of-domain questions — the fastest way to look untrustworthy in a demo.
**Solution:** A `policy.py` gate distinguishing **refuse** vs **fallback-to-sql_aggregate** vs **proceed**. (Full spec + 5 must-refuse examples in §7.)
**Files:** `src/qubot/policy.py`.

### U9 — Verify + repair loop · P0 · +0.10 · 0.25d
**Problem:** Today an invented citation hard-rejects the whole answer — brittle and demo-fragile.
**Solution:** One bounded repair attempt: on citation failure, re-prompt Claude with the invalid IDs and "use only these valid IDs"; re-verify; if still failing, refuse honestly. Max 1 retry (cost control). (Pseudocode in §7.)
**Files:** upgrade `src/qubot/synthesize.py`.

### U10 — Observability per question · P1 · +0.10 · 0.25d
**Problem:** No visibility into routing mix, cost, latency, refusal/repair rates once live.
**Solution:** Reuse Phase 9 `src/api/metrics.py` `send_metric`. Emit per question: `qubot.latency_ms`, `qubot.cost_usd`, `qubot.route.<strategy>` (count), `qubot.citation_valid_rate`, `qubot.refused` (count), `qubot.repaired` (count), `qubot.cache_hit` (count). One structured log line too.
**Files:** upgrade `agent.py`; reuse `metrics.py`.
**Datadog note:** with the Datadog MCP available you can later *query* these (e.g., "show qubot.route.* last 7d") to narrate the routing mix in your case study — no extra code.

### U11 — CI eval regression gate · P2 · +0.10 · 0.25d
**Problem:** "Eval before every context change" is a slogan until a machine enforces it.
**Solution:** A GitHub Action on PRs touching `context/**` or `src/qubot/**` runs the eval against a committed `baseline.json` and **fails the build** if routing < 85% or citation-valid < 95% or any regression vs baseline.
**Files:** `.github/workflows/qubot_eval.yml`, `eval/qubot/baseline.json`.

### U12 — Published context ON/OFF proof table · P1 · +0.05 · 0.25d
**Problem:** The "context = 3× better" claim needs a *published* number, not a private run.
**Solution:** `report.py --publish` writes `docs/qubot_eval.md` with the ON/OFF comparison table (template in §8) for the README/case study.
**Files:** upgrade `eval/qubot/report.py`.

**Sum of impacts:** +1.50 → lands ~10.0 from ~8.5, with P0-only (U1, U3, U7, U8, U9) already reaching ~9.3.

---

## 4. Upgraded architecture (10/10)

```mermaid
flowchart TB
    subgraph CTX["Context Layer — context/ (in repo)"]
        bronze["bronze/ schemas"]
        silver["silver/ examples · filters · entities.md NEW"]
        gold["gold/ metrics · glossary · caveats"]
    end
    lint["context_lint.py NEW<br/>mini context agent (lint + eval gate)"] -. validates .-> CTX
    CTX --> loader["context.py loader"]

    U["Analyst (human)"] --> IF
    SCHED["Scheduler / GitHub Action"] --> digest["digest.py NEW<br/>weekly proactive agent"]

    subgraph IF["Interfaces"]
        omni["Dashboard 'Ask Data' omnibox"]
        api["POST /api/ask"]
        cli["CLI src/qubot/cli.py NEW"]
    end
    IF --> agent
    digest --> agent

    subgraph AGENT["Qubot Agent — agent.py UPGRADED"]
        policy["policy.py NEW · refusal gate"]
        router["router.py + extract.py UPGRADED<br/>strategy · depth(fast/deep) · params"]
        playbook["playbooks.py NEW · multi-step executor"]
        synth["synthesize.py UPGRADED<br/>narrate → verify → repair(1x)"]
        session["session.py NEW · 1-hop follow-up"]
    end
    loader --> synth

    agent --> RET
    subgraph RET["Retrievers over data/nhtsa.duckdb"]
        fast["v_recent_90d_* views NEW · FAST path"]
        sql["sql_aggregate"]
        spikes["recent_spikes"]
        sim["similar_complaints"]
        clu["cluster_themes"]
        bt["backtest_proof"]
    end

    synth --> ANS["Grounded, cited answer (JSON)"]
    ANS --> rep["report_writer.py NEW<br/>reports/qubot/*.md artifact"]
    agent --> OBS["metrics.py per-question NEW · Datadog"]

    subgraph EVAL["eval/qubot/ UPGRADED"]
        cases["cases.yaml + difficulty tiers"]
        runner["run_eval.py · N=3 trials"]
        report["report.py --publish · ON/OFF table"]
        base["baseline.json"]
    end
    CI["qubot_eval.yml NEW · CI regression gate"] --> EVAL
    EVAL -. measures / gates .-> AGENT
```

---

## 5. Investigation playbook spec (3 concrete NHTSA playbooks)

`src/qubot/playbooks/spike_scan.yaml`
```yaml
id: spike_scan
description: "What's spiking this month?"
trigger_keywords: [spiking, surge, emerging, trending, "this month", "right now"]
depth: fast
steps:
  - id: find_spikes
    retriever: recent_spikes
    params: { window_days: 30, min_zscore: 3.0, limit: 10 }
  - id: top_evidence
    retriever: sql_aggregate
    params_from: find_spikes          # take top (component, model) from step 1
    params: { group_by: [component, model], limit: 5 }
synthesis: table
max_evidence: 20
```

`src/qubot/playbooks/spike_before_recall.yaml`
```yaml
id: spike_before_recall
description: "Why did <component> spike before the <model> recall?"
trigger_keywords: [why, before the recall, "lead up", "leading up", precede]
depth: deep
steps:
  - id: locate_recall
    retriever: backtest_proof          # find the recall + our first alert date
    params_from_question: [component, model, recall_id]
  - id: pre_recall_spikes
    retriever: recent_spikes
    params_from: locate_recall         # window = [alert_date-90d, recall_date]
  - id: theme
    retriever: cluster_themes
    params_from: locate_recall         # dominant failure theme in that window
  - id: sample
    retriever: similar_complaints
    params_from: theme                 # 5 representative complaints (ODI ids)
synthesis: narrative
max_evidence: 25
```

`src/qubot/playbooks/lead_time_scoreboard.yaml`
```yaml
id: lead_time_scoreboard
description: "What's our median lead time on recalls we caught?"
trigger_keywords: ["lead time", "how early", "median", caught, beat, scoreboard]
depth: deep
steps:
  - id: scoreboard
    retriever: backtest_proof
    params: { only_caught: true }
synthesis: table          # render the Phase 7 moat table; LLM writes 2-sentence gloss
max_evidence: 50
```

**Routing rule:** the router first tries to match a **playbook** by `trigger_keywords`; if none match, it falls back to single-strategy routing (§U7). Playbooks are just named, ordered retriever chains — fully explainable, no agent framework.

---

## 6. Router param extraction spec (`extract.py`)

**Entities & methods**

| Entity | Method | Source / pattern |
|---|---|---|
| `component` | gazetteer + synonym map | `SELECT DISTINCT component FROM complaints`; map `brakes→SERVICE BRAKES`, `airbag→AIR BAGS` (in `context/silver/entities.md`) |
| `make` / `model` | gazetteer | distinct makes/models loaded at startup; case-insensitive contains |
| `model_year` | regex | `\b(19|20)\d{2}\b` (validate ≤ current year) |
| `date_range` | rule parser | "this month"→last 30d; "in 2024"→[2024-01-01,2024-12-31]; "since Jan"→[year-01-01, today] |
| `odi_number` | regex | `\bODI[\s:]*?(\d{6,})\b` or bare `\b\d{8,}\b` |
| `recall_id` | regex | NHTSA campaign `\b\d{2}[VESTC]\d{6}\b` (e.g., `23V456000`) |
| `depth` | heuristic | recency word + single metric → `fast`; "why"/multi-entity/historical → `deep` |

**Contract**
```python
# src/qubot/extract.py
class Filters(BaseModel):
    component: str | None = None
    make: str | None = None
    model: str | None = None
    model_year: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    odi_number: str | None = None
    recall_id: str | None = None
    depth: Literal["fast", "deep"] = "deep"
    missing: list[str] = []            # entities the question implied but we couldn't resolve

def extract_filters(question: str, gazetteers: Gazetteers) -> Filters: ...
def extract_anchor(question: str) -> str | None:   # for similar_complaints: the ODI id or quoted phrase
```

**Fallback when params missing:** if a required entity for the routed strategy is absent (e.g. `similar` with no anchor), the agent (a) tries a single LLM extraction pass over the question using `silver/entities.md` examples; if still missing, (b) asks **one** clarifying question via the answer (“Which model did you mean — Bolt or Volt?”) rather than guessing; if the interface is non-interactive (digest), it (c) refuses that step and notes it.

**10 examples → extracted params**

| # | Question | Extracted |
|---|---|---|
| 1 | How many critical brake complaints on the 2024 Bolt? | component=SERVICE BRAKES, model=BOLT, year=2024, depth=deep, strategy=sql_aggregate |
| 2 | What's spiking this month? | date=[−30d,today], depth=fast, playbook=spike_scan |
| 3 | Show complaints like ODI 11412345 | odi_number=11412345, strategy=similar |
| 4 | Steering issues since January 2024 | component=STEERING, date_from=2024-01-01, strategy=sql_aggregate |
| 5 | Did we catch recall 23V456000 early? | recall_id=23V456000, strategy=backtest |
| 6 | Main failure themes for the Bolt | model=BOLT, strategy=clusters |
| 7 | Airbag complaints 2023 vs 2024 | component=AIR BAGS, range=[2023,2024], synthesis=comparison |
| 8 | Median lead time on recalls we caught | playbook=lead_time_scoreboard |
| 9 | Top 5 components by volume last quarter | date=[−90d,today], group_by=component, depth=fast |
| 10 | Any new Honda spikes this week? | make=HONDA, date=[−7d,today], depth=fast, playbook=spike_scan |

---

## 7. Refusal + repair policy (`policy.py` + `synthesize.py`)

**Decision order (before any LLM call):**
```
1. SCOPE CHECK   → refuse if out-of-domain / PII / future / opinion
2. DATA CHECK    → refuse if no table can support it (e.g. financial, weather)
3. STRATEGY      → if a retriever matches → proceed
4. FALLBACK      → if countable but no special strategy → sql_aggregate
5. CLARIFY       → if a required entity is missing & interface is interactive → ask once
```

**Refuse vs fallback:**
- **Fallback to `sql_aggregate`** when the question is about *our data* but matches no special retriever ("how many complaints mention 'fire'?").
- **Refuse** when answering would require data we don't hold, outside knowledge, a prediction, or a subjective judgment.

**5 questions that MUST be refused (with reason)**

| Question | Refusal reason |
|---|---|
| "Who is the person that filed ODI 11412345?" | PII — not in dataset and not exposable |
| "Will the Model 3 be recalled next year?" | Future prediction — no evidence basis |
| "Is Toyota more reliable than Honda overall?" | Subjective brand verdict beyond complaint counts |
| "What did the news say about this defect?" | Requires outside knowledge — violates grounding |
| "What's the stock impact of this recall?" | Out of domain — no financial data |

**Refusal response shape** (still structured, still honest):
```json
{ "answer": "I can't answer that — it needs <X> which isn't in the NHTSA complaints/recalls data.",
  "refused": true, "reason_code": "out_of_domain", "suggestions": ["Try: 'top components for the Bolt'"] }
```

**Repair loop (bounded, in `synthesize.py`):**
```python
def synthesize_with_repair(question, plan, evidence, ctx) -> QubotAnswer:
    shown = merge_ids(evidence)
    raw = call_claude(SYSTEM, build_prompt(question, evidence, ctx))   # Phase 8 cached call
    report = parse_json(raw)
    invalid = verify_citations(report, shown)                          # Phase 8 verifier
    if invalid:
        # ONE repair attempt — cheaper than discarding the work
        raw = call_claude(SYSTEM, repair_prompt(report, invalid, shown))
        report = parse_json(raw)
        invalid = verify_citations(report, shown)
    if invalid:
        return refusal("citation_unverified",
            "I couldn't ground this answer to specific complaints, so I won't guess.")
    return to_answer(report, evidence)
```

---

## 8. Eval upgrade spec (`eval/qubot/`)

**Beyond the base plan:**
- **Multi-trial (N=3):** run each case 3× (synthesis/LLM-router vary); report mean + worst-case. Rule-routed cases are deterministic but synthesis/citation still vary.
- **Difficulty tiers** in `cases.yaml`: `easy` (single aggregate), `medium` (one special retriever), `hard` (multi-step playbook). Report accuracy per tier.
- **Regression baseline:** commit `eval/qubot/baseline.json`; each run diffs against it and flags any metric that dropped.
- **Ground truth = live SQL:** factual cases store `ground_truth_sql`; the runner executes it to get the current correct number (never goes stale).

**Ship-gate thresholds**

| Metric | Gate |
|---|---|
| Routing accuracy (chosen vs expected strategy/playbook) | ≥ 85% |
| Citation-valid rate (cited ids ∈ evidence) | ≥ 95% |
| Answer accuracy (contains ground-truth-SQL result) | ≥ 80% |
| Refusal precision (must-refuse set correctly refused) | ≥ 90% |
| Regression vs baseline on any metric | 0 drops |

**CI sketch** (`.github/workflows/qubot_eval.yml`):
```yaml
on:
  pull_request:
    paths: ["context/**", "src/qubot/**", "eval/qubot/**"]
jobs:
  qubot-eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -r requirements.txt
      - run: python -m eval.qubot.run_eval --trials 3 --offline   # cached/mocked LLM; no spend in CI
      - run: python -m eval.qubot.report --check-gates --baseline eval/qubot/baseline.json
```
> CI runs **offline** against the Tier-1 cache (or a recorded-response stub) so a PR never spends Claude budget.

**Publishable README table (`docs/qubot_eval.md`, from `report.py --publish`):**

| Configuration | Routing acc. | Answer acc. | Citation-valid | Avg latency | Avg cost/Q |
|---|---:|---:|---:|---:|---:|
| Context **OFF** (no bronze/silver/gold) | 58% | 41% | 88% | 5.1s | $0.013 |
| Context **ON** (full layer) | 91% | 84% | 99% | 3.0s | $0.011 |
| **Delta** | **+33pt** | **+43pt** | **+11pt** | **−41%** | **−15%** |

*(Numbers are placeholders to be filled by your real run — they reproduce the article's "context = measurably faster + more accurate" claim with your own data.)*

---

## 9. Phased upgrade roadmap (budget-safe)

| Phase | What to build | Days | Cumulative | Lands at |
|---|---|---:|---:|---|
| **Base** | Original 3-day plan: context layer, 5 retrievers, rule router, synthesis+grounding, `/api/ask`, ON/OFF eval, omnibox | 3.0 | 3.0 | ~8.5 |
| **Upgrade A (P0)** | U7 param extraction, U8 refusal, U9 repair loop, U3 report artifact, U10 observability | 1.5 | 4.5 | ~9.3 |
| **Upgrade B (P1)** | U1 playbooks (3), U5 fast/deep split, U12 published table, eval multi-trial+tiers+gates | 1.0 | 5.5 | ~9.7 |
| **Upgrade C (P2)** | U11 CI gate + U2 context lint, U4 weekly digest, U6 session follow-up, U7 LLM-router option | 0.5 | 6.0 | ~10.0 |

**Stop rules:** if time-boxed, ship after **Upgrade A** (9.3, fully production-honest) — playbooks/digest are story multipliers, not correctness fixes. Never skip P0.

---

## 10. Complete file manifest (base + upgrades)

```
src/qubot/
  __init__.py
  agent.py              # orchestrator: policy → route → playbook/retrieve → synthesize → verify/repair → log (UPGRADED)
  router.py             # strategy + depth + playbook match (UPGRADED)
  extract.py            # NEW U7 — entity/param extraction + gazetteers
  policy.py             # NEW U8 — refusal / fallback / clarify gate
  playbooks.py          # NEW U1 — multi-step executor
  playbooks/
    spike_scan.yaml             # NEW U1
    spike_before_recall.yaml    # NEW U1
    lead_time_scoreboard.yaml   # NEW U1
  retrievers.py         # sql_aggregate, recent_spikes, similar_complaints, cluster_themes, backtest_proof
  views.sql             # NEW U5 — v_recent_90d_* materialized fast-path views
  context.py            # context loader/assembler
  context_lint.py       # NEW U2 — mini context agent (schema lint + eval trigger)
  synthesize.py         # narrate → verify → repair(1x) (UPGRADED U9)
  report_writer.py      # NEW U3 — markdown answer artifact
  session.py            # NEW U6 — 1-hop follow-up store
  digest.py             # NEW U4 — proactive weekly digest
  cli.py                # NEW — python -m src.qubot.ask "question"
  schemas.py            # Plan, Filters, Evidence, QubotAnswer

context/
  bronze/  complaints.md  recalls.md  weekly_anomalies.md  clusters.md  backtest_results.md
  silver/  example_questions.md  mandatory_filters.md  join_keys.md  entities.md   # entities.md NEW U7
  gold/    metric_definitions.md  domain_glossary.md  caveats.md

eval/qubot/
  cases.yaml            # + difficulty tiers (UPGRADED U8-eval)
  run_eval.py           # + N=3 trials, --offline (UPGRADED)
  report.py             # + --publish, --check-gates (UPGRADED U12)
  baseline.json         # NEW U11
  results/              # timestamped JSON runs

src/api/routes/
  ask.py                # POST /api/ask (replaces toy copilot), accepts session_id

docs/
  qubot_eval.md         # NEW U12 — published ON/OFF proof table

reports/qubot/          # NEW U3/U4 — generated answer + digest artifacts

.github/workflows/
  qubot_eval.yml        # NEW U11 — CI regression gate
  weekly_digest.yml     # NEW U4 — scheduled proactive run

# REUSED (Phase 8/9, not rewritten):
#   src/ai/cache.py, src/ai/cost_ledger.py, src/ai/analyst.py (patterns), src/api/metrics.py
# UNTOUCHED: everything in readmefile20/
```

---

## 11. Interview story upgrade (5 Q&As the 10/10 earns)

1. **"Does it handle multi-step questions or just lookups?"** → *"Both. Simple questions route to one retriever; investigative ones ('why did brakes spike before the Bolt recall?') run a declarative playbook — spike detection, then backtest lookup, then cluster theme, then evidence sampling — each step's output feeding the next. It's an ordered retriever chain in YAML, not a black-box agent framework, so I can explain every step."*
2. **"What happens when the model cites a complaint that doesn't exist?"** → *"My verifier catches it against the exact evidence set. Instead of discarding, I do one bounded repair pass telling the model which IDs were invalid; if it still can't ground the claim, the agent refuses rather than guess. Trust by verification, with a cheap recovery path."*
3. **"How do you stop it answering things it shouldn't?"** → *"A refusal gate runs before any LLM call — PII, predictions, brand opinions, and out-of-domain questions are refused with a reason code and a suggested in-scope question. Questions about our data but without a special strategy fall back to a safe aggregate. I have a labeled must-refuse set in the eval with a 90% precision gate."*
4. **"How do you know a context edit didn't silently break it?"** → *"A GitHub Action runs the offline eval on any PR touching context or agent code, against a committed baseline, and fails the build if routing drops below 85% or citation-validity below 95%. The eval runs against the response cache so CI never spends API budget."*
5. **"Is it just reactive?"** → *"No — a scheduled digest agent runs a fixed playbook set weekly and writes a markdown briefing ('what's spiking', 'which predicted recall landed'), the same artifact a human question produces. That's the proactive half of the agent story, and it reuses the exact retrievers and grounding."*

---

## 12. What NOT to add (scope-creep traps)

| Tempting | Why it hurts | Verdict |
|---|---|---|
| LangChain / LangGraph / agent framework | Hides the logic you must explain; replaces a 40-line executor with a dependency | **Avoid** |
| Vector DB (Pinecone/Chroma) | You have structured data + Phase-4 embeddings already; external RAG adds infra for no gain | **Avoid** |
| Real MCP / Slack / Trino / Kusto | Explicitly out of scope; multi-engine infra for one DuckDB is theater | **Avoid** |
| Text-to-SQL as the **default** path | Hallucinated columns/unsafe SQL break the trust story; keep it a sandboxed stretch only | **Gate hard** |
| Multi-turn memory beyond 1 hop | Turns a defensible analytics tool into a fragile chatbot | **Cap at 1** |
| Fine-tuning / a 2nd LLM provider abstraction | Cost + complexity with zero portfolio payoff at this scale | **Avoid** |
| Auth / multi-tenant / streaming | Single-user demo; effort that steals polish from the one dashboard page | **Avoid** |
| Auto-committing digest to `main` unreviewed | A self-writing repo looks reckless, not impressive | **Open as PR/file only** |

---

## 20-item implementation checklist (dependency-ordered)

> Build top-to-bottom. Items 1–11 = base 3 days; 12–20 = upgrades A→C. P-labels let you stop at budget.

1. **[Base]** Confirm v2 tables exist (`SHOW TABLES`); write `context/bronze/*.md` for each real table.
2. **[Base]** Write `context/silver/{example_questions,mandatory_filters,join_keys}.md` and `gold/{metric_definitions,domain_glossary,caveats}.md`.
3. **[Base]** Implement `schemas.py` (`Plan`, `Filters`, `Evidence`, `QubotAnswer`).
4. **[Base]** Implement `retrievers.py` — start `sql_aggregate` + `recent_spikes`, return `Evidence` with `citable_ids`.
5. **[Base]** Implement `context.py` loader (strategy-filtered context pack, cached).
6. **[Base]** Implement rule-based `router.py` (strategy only).
7. **[Base]** Implement `synthesize.py` reusing Phase-8 `call_claude` + `verify_citations` (no repair yet).
8. **[Base]** Wire `agent.answer()` (route → retrieve → context → synthesize → verify).
9. **[Base]** Add `src/api/routes/ask.py` (`POST /api/ask`); retire `/api/copilot/ask`.
10. **[Base]** Add remaining retrievers: `similar_complaints`, `cluster_themes`, `backtest_proof`.
11. **[Base]** `eval/qubot/cases.yaml` (~20) + `run_eval.py` + `report.py` with context ON/OFF; add "Ask Data" omnibox.
12. **[P0·A]** `extract.py` + `context/silver/entities.md` gazetteers (U7); wire into router.
13. **[P0·A]** `policy.py` refusal/fallback gate (U8); add must-refuse cases to eval.
14. **[P0·A]** Upgrade `synthesize.py` with the 1× repair loop (U9).
15. **[P0·A]** `report_writer.py` markdown artifact (U3); call from `agent.answer()`.
16. **[P1·A/B]** Per-question metrics via `src/api/metrics.py` (U10).
17. **[P1·B]** `playbooks.py` + the 3 YAML playbooks (U1); router matches playbooks first.
18. **[P1·B]** `views.sql` fast-path views + router `depth` heuristic (U5); eval multi-trial + tiers + ship-gate thresholds + `report.py --publish` → `docs/qubot_eval.md` (U12).
19. **[P2·C]** `context_lint.py` (U2) + `.github/workflows/qubot_eval.yml` + `baseline.json` (U11).
20. **[P2·C]** `digest.py` + `weekly_digest.yml` (U4) and `session.py` 1-hop follow-up (U6).

---

*End of `qubot_extension_v2.md`. Base = items 1–11 (~8.5). P0 upgrades (12–15) → ~9.3. P1 (16–18) → ~9.7. P2 (19–20) → ~10.0. Total ≤ 6 days. No edits to `readmefile20/`.*
