# Qubot-for-QualityIQ — v3 Architecture & Build Spec (Final)

> **Supersedes** `qubot_extension_v2.md`. This is a complete, self-contained spec — you build from this
> document alone. Every blocker and gap from the Principal-Architect review (Jul 2026) is fixed and
> baked into the *base* design, not deferred to upgrade tiers.
>
> Scope unchanged: 6 days max, built after Phase 8, all new files, **zero edits to `readmefile20/`**,
> no Slack / MCP / Kusto / Trino / LangChain / vector DB, real NHTSA data only.
>
> **Non-negotiable rule (unchanged): the database computes the numbers; the LLM only narrates them.**

---

## 0. v2 → v3 change log (review finding → fix)

| # | Review finding | Fix | Section |
|---|---|---|---|
| B1 | Two conflicting `call_claude` contracts (live `claude_client.py` vs phase-8 doc) | ONE pinned contract; code is the contract, not prose | §1 |
| B2 | Designed against tables that don't exist (`nhtsa.duckdb` absent) | Hard gate **G0 schema freeze** before any Qubot code | §2 |
| B3 | Pipeline order bug: policy ran before extraction; context loaded after retrieval | Corrected 9-stage lifecycle | §3 |
| B4 | "Offline CI" contradicts "live ground-truth SQL" | Frozen fixture DB committed for CI; live mode local-only | §10 |
| B5 | Gates statistically underpowered at ~20 cases | ≥60 cases (20 seeds × 3 paraphrases), per-tier reporting | §10 |
| Box 3 | No `Plan` object; playbook `on_empty` + `params_from` undefined; trigger collisions | Full `Plan` schema; `bind:` DSL; `on_empty` semantics; specificity scoring | §4, §7 |
| Box 4 | b/s/g naming borrowed from medallion; no drift check; no context matrix; no token cap | Renamed `schemas/routing/semantics`; DB-drift lint; explicit matrix; 3k-token cap | §6 |
| Box 5 | Loader returned one concatenated blob | Versioned `ContextResource` list (name + sha256) | §6 |
| Box 6 | No `context_version`; lint priority contradicted risk table | Version stamp in every answer/report/baseline; lint promoted into base | §6, §10 |
| Box 7 | No over-refusal gate, no fast-path checks, no latency gate, placeholder-table risk | New gates + publish guard that refuses placeholder numbers | §10 |
| Box 8/9 | "Materialized views" don't exist in DuckDB; perf framing was theater; `recent_spikes` can't serve historical windows | Fast path reframed as **skip-LLM trust tier**; plain views; `spikes_in_window` | §5, §8 |
| Box 10 | No per-retriever param schemas; `group_by` identifier injection unaddressed | Registry with Pydantic param models; identifier allowlist; `read_only=True` | §5 |
| Arrows | `QubotAnswer` never specified; no per-question cost ceiling; no repair telemetry; no `data_as_of` | All specified | §4, §9 |
| Scope | `session.py` weakest-value item; `comparison` mode dangling; "interviewer" persona in personas table | Session **cut**; comparison **specified** (SQL computes deltas); persona moved to success metrics | §12 |

---

## 1. Pinned contracts (fixes B1)

**Rule: the code is the contract.** `readmefile20/phase8_ai_analyst.md` stays untouched as a plan
document, but where its prose disagrees with these signatures, **these signatures win**. Phase 8 is
implemented *to this contract*; Qubot imports it; nothing defines a second client.

### 1.1 The one LLM client — `src/ai/claude_client.py` (extend the live module, never fork it)

```python
# src/ai/claude_client.py  — EXISTING module, extended with `tag` + provider routing
@dataclass(frozen=True)
class ClaudeResult:
    text: str
    tokens_used: int
    cost_est: float
    cache_hit: bool

def call_llm(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",          # cost attribution ("qubot", "qubot_repair", "rca", ...)
) -> ClaudeResult: ...

def call_claude(...) -> ClaudeResult: ...  # backward-compatible alias → call_llm
```

- **Primary entrypoint is `call_llm`.** `call_claude` remains as a backward-compatible alias.
- **Provider routing** via `LLM_PROVIDER` env (`claude` | `glm`). Claude uses Anthropic;
  GLM uses NVIDIA NIM (OpenAI-compatible). One client, one cache/budget/ledger path — never two modules.
- Argument order is **prompt-first** (matches the live module today).
- `tag` replaces phase-8's `report_id` for ledger attribution; it flows into the existing
  `log_claude_call` row.
- Two-tier cache and daily budget check stay exactly where they are (`src/data/db.py`).
- **Phase 8's `analyst.py` must import `call_llm` (or `call_claude`), not define its own.**
  Qubot never ships with two clients.
- **Tests are hermetic:** `QUBOT_TESTING=1` disables `.env` loading during pytest (`config.py`, `api/main.py`).

### 1.2 The one citation verifier — `src/ai/grounding.py` (NEW, single implementation)

```python
# src/ai/grounding.py
def verify_citations(report: dict, shown_ids: set[str]) -> list[str]:
    """Return the list of cited IDs NOT present in shown_ids. Empty list = grounded.
    ID kinds: ODI numbers (complaints) and NHTSA campaign numbers (recalls).
    Used by BOTH Phase-8 RCA reports and Qubot. One implementation, one behavior."""
```

### 1.3 Citation unit (unchanged)

`odi_number` for complaints, `recall_id` (NHTSA campaign number, e.g. `23V456000`) for recalls.

---

## 2. Gate G0 — schema freeze (fixes B2; replaces v2 "OQ1")

**Qubot has zero lines of code until G0 passes.** This was an "open question" in v2; it is the
single hardest precondition and is now a named, checkable gate.

```
G0 CHECKLIST — run against data/nhtsa.duckdb:
  [ ] SHOW TABLES returns: complaints, recalls, weekly_anomalies,
      clusters, cluster_assignments, backtest_results
  [ ] For each table: DESCRIBE output pasted verbatim into context/schemas/<table>.md
  [ ] Row counts recorded (they seed the eval fixture, §10.2)
  [ ] max(date_received) recorded  →  this is the first `data_as_of` value
  [ ] Phase-8 modules import cleanly: call_claude (with tag=), verify_citations
  [ ] python -m src.qubot.context_lint passes drift check (§6.4) against the frozen schema
```

If any line fails, the fix happens in the *phase that owns it* — never by Qubot working around it.
The `DESCRIBE` output in `context/schemas/` is thereafter the **only** source of truth for column
names in retrievers, gazetteers, and the identifier allowlist (§5.4) — a deliberately closed loop.

---

## 3. Request lifecycle — corrected order (fixes B3)

v2 ran the policy gate before extraction (so "clarify: which model?" had no inputs) and loaded
context after retrieval. The v3 order, which every surface goes through identically:

```
 1. normalize   — length cap, strip/unicode-normalize, reuse validate_question()
 2. extract     — deterministic entities (regex + gazetteers). No LLM. Safe on garbage.
 3. policy      — refuse / fallback / clarify / proceed — now ENTITY-AWARE
 4. route       — playbook first (specificity-scored §7.3), else strategy, else fallback
 5. plan        — build the Plan object (§4.2). Everything downstream carries it.
 6. execute     — retrievers via the registry (read-only conn, validated params, on_empty)
 7. context     — load the strategy-filtered, token-capped, versioned context pack
 8. synthesize  — Claude narrates → verify → repair(1x) → verify → refuse if still invalid
                  (fast-path answers SKIP this stage entirely — §8)
 9. emit        — QubotAnswer + markdown report + per-question metrics, all embedding Plan
```

Why this order is load-bearing:
- **extract before policy**: the refuse-vs-fallback call ("is this about our data?") and the
  clarify decision ("which model did you mean?") both consume `Filters` — including
  `Filters.missing`. Keyword-only policy cannot tell *"Is Toyota more reliable than Honda?"*
  (refuse: subjective) from *"Toyota vs Honda complaint counts"* (proceed: comparison).
- **plan before execute**: the Plan is the audit artifact; building it first means even a
  mid-execution failure produces an explainable record.
- **context after execute**: the pack is chosen by *route* (known at step 4) but assembled next
  to synthesis so evidence volume can inform truncation within the token cap.

### 3.1 Single entry contract (all surfaces)

```python
# src/qubot/agent.py — the ONLY entry point. CLI, API, and digest all call this.
def answer(
    question: str,
    *,
    surface: Literal["api", "cli", "digest"],
    filters_override: Filters | None = None,      # follow-up / tests only
    param_overrides: dict | None = None,          # group_by / limit tweaks
    prior_plan: Plan | None = None,               # audit: parent follow-up
    followup_changes: list[str] | None = None,
    route_lock: tuple[str, str] | None = None,    # follow-up: preserve prior route
    ) -> QubotAnswer: ...
```

- `POST /api/ask` (`src/api/routes/ask.py`) **inherits the existing** `require_api_key`
  dependency and slowapi rate limit already used by the toy copilot it replaces. Auth is
  already free in this codebase; keep it.
- One eval case asserts CLI and API produce the identical route for the same question
  (surface-parity check).

### 3.2 Per-question ceilings (new)

| Ceiling | Value | Enforced by |
|---|---|---|
| LLM calls per question | **2** (synthesis + 1 repair) | `agent.py` counter on Plan |
| Evidence rows per answer | playbook `max_evidence` (≤50) | registry param models (`le=50`) |
| Retriever steps per question | 5 | playbook executor |
| Daily budget | existing Phase-8 cap | `check_budget()` (unchanged) |

A runaway question can no longer consume the day's budget.

---

## 4. Core schemas — specified FIRST (fixes "QubotAnswer is the product")

`src/qubot/schemas.py` is **build item #1** after G0. Every other module conforms to it.

### 4.1 `Filters` (extraction output)

```python
class Filters(BaseModel):
    component:  str | None = None      # gazetteer-normalized (brakes → SERVICE BRAKES)
    make:       str | None = None
    model:      str | None = None
    model_year: int | None = None
    date_from:  date | None = None
    date_to:    date | None = None
    odi_number: str | None = None      # \bODI[\s:]*?(\d{6,})\b or bare \b\d{8,}\b
    recall_id:  str | None = None      # \b\d{2}[VESTC]\d{6}\b
    missing:    list[str] = []         # entities the question implied but we couldn't resolve
```

### 4.2 `Plan` (the audit artifact — NEW in v3)

```python
class StepRecord(BaseModel):
    step_id: str
    retriever: str
    params: dict                        # post-validation, as executed
    row_count: int
    elapsed_ms: int
    on_empty_action: Literal["none", "aborted", "skipped"] = "none"

class RepairRecord(BaseModel):
    invalid_ids: list[str]              # what Claude invented
    source_retrievers: list[str]        # which evidence sets they were checked against
    succeeded: bool                     # did the repair pass re-verification

class Plan(BaseModel):
    question_norm: str
    surface: Literal["api", "cli", "digest"]
    policy_decision: Literal["proceed", "refuse", "fallback", "clarify"]
    reason_code: str | None = None      # e.g. "out_of_domain", "pii", "future_prediction"
    filters: Filters
    route_kind: Literal["playbook", "strategy", "fast"]
    route_id: str                       # e.g. "spike_before_recall" or "sql_aggregate"
    matched_triggers: list[str] = []    # which keywords fired (routing explainability)
    depth: Literal["fast", "deep"]
    steps: list[StepRecord] = []
    context_resources: list[str] = []   # "routing/entities.md@a1b2c3d4" (name@sha256[:8])
    context_version: str = ""           # hash over all loaded resource hashes
    llm_calls: int = 0
    repair: RepairRecord | None = None
```

The Plan is embedded in every `QubotAnswer`, printed in every markdown report, and is the direct
answer to the interview question *"show me why it answered that."*

### 4.3 `Evidence` (retriever output — stable shape, required by the `bind:` DSL §7.2)

```python
class Evidence(BaseModel):
    retriever: str
    rows: list[dict]                    # column → value; the ONLY shape playbooks may bind from
    citable_ids: list[str]              # ODI / campaign numbers present in rows
    sql: str                            # the exact statement executed (audit)
```

**Retriever *output* columns are a frozen contract (fixes the silent bind-break class).**
G0 freezes *table* schemas, but `bind:` references row *columns* — `locate_recall.rows[0].alert_date`,
`theme.rows[0].theme_label`. A retriever refactor that renames an output column silently breaks
every playbook that binds it. Freeze them: each retriever's registry entry (or
`context/schemas/retrievers.md`) documents its exact output columns, and the eval adds **one
assertion per retriever** on its output column set. ~30 min of work; prevents the demo-crash class.

### 4.4 `QubotAnswer` (the product)

```python
class Citation(BaseModel):
    id: str
    kind: Literal["odi", "recall"]

class QubotAnswer(BaseModel):
    answer: str                         # prose (deep) or deterministic rendering (fast)
    citations: list[Citation] = []
    evidence: list[Evidence] = []
    plan: Plan
    refused: bool = False
    reason_code: str | None = None
    suggestions: list[str] = []         # in-scope alternatives when refusing/clarifying
    cost_usd: float = 0.0
    latency_ms: int = 0
    cache_hit: bool = False
    data_as_of: date                    # max ingest date — stamped on EVERY answer (§8.3)
    report_path: str | None = None      # markdown artifact location
```

---

## 5. Data layer — retriever registry (fixes Box 10)

### 5.1 The registry (the whole "framework" — ~15 lines, not an ABC hierarchy)

Every retriever declares its parameter schema; nothing executes unvalidated. This reconstructs the
one property of MCP tool protocol worth keeping (declared tool schemas) without the protocol.

```python
# src/qubot/retrievers.py
class SqlAggregateParams(BaseModel):
    filters: Filters
    group_by: list[str] = Field(default_factory=lambda: ["component"])
    limit: int = Field(10, le=50)

class SpikesInWindowParams(BaseModel):
    date_from: date | None = None       # None → default recent window (last 30d)
    date_to: date | None = None
    min_zscore: float = 3.0
    make: str | None = None
    limit: int = Field(10, le=50)

class SimilarComplaintsParams(BaseModel):
    anchor_odi: str | None = None
    anchor_text: str | None = None
    limit: int = Field(5, le=25)

class ClusterThemesParams(BaseModel):
    filters: Filters
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(5, le=25)

class BacktestProofParams(BaseModel):
    recall_id: str | None = None
    component: str | None = None
    model: str | None = None
    only_caught: bool = False

RETRIEVERS: dict[str, tuple[type[BaseModel], Callable[..., Evidence]]] = {
    "sql_aggregate":      (SqlAggregateParams,      sql_aggregate),
    "spikes_in_window":   (SpikesInWindowParams,    spikes_in_window),
    "similar_complaints": (SimilarComplaintsParams, similar_complaints),
    "cluster_themes":     (ClusterThemesParams,     cluster_themes),
    "backtest_proof":     (BacktestProofParams,     backtest_proof),
}
```

Adding retriever #6 = write the function + its params model + one registry line + eval cases.
No changes to `agent.py` or `playbooks.py`.

### 5.2 `recent_spikes` → `spikes_in_window` (fixes the signature lie)

The `spike_before_recall` playbook needs spikes in a **historical** window
(`[alert_date − 90d, recall_date]`). A retriever named "recent" either hides a window parameter
(name lies) or can't serve the playbook (playbook fails). Renamed with explicit window params;
"recent" is just the default when both dates are `None`.

### 5.3 Connection discipline

```python
def _conn() -> duckdb.DuckDBPyConnection:
    return duckdb.connect("data/nhtsa.duckdb", read_only=True)   # ALWAYS
```

Read-only kills both the injection blast radius and DuckDB single-writer lock contention with
the ingestion pipeline. One line; strong interview paragraph.

### 5.4 SQL safety — the real surface is identifiers, not values

- **Values** (make, dates, ODI numbers): bound `?` parameters, always. Trivially safe.
- **Identifiers** (`group_by` columns, table names): *cannot* be bound parameters — they are
  interpolated. Every identifier is validated against an allowlist **derived at startup from the
  frozen `context/schemas/*.md` column lists** (the same files G0 froze). Unknown identifier →
  `ValueError` before any SQL string is built.
- **LIMIT**: enforced via `Field(le=...)` in the param models — at the boundary, not by hope.

```python
ALLOWED_GROUP_BY = load_columns_from_context_schemas()   # closed loop with §6

def _safe_ident(col: str) -> str:
    if col not in ALLOWED_GROUP_BY:
        raise ValueError(f"unknown column: {col!r}")
    return col
```

---

## 6. Context layer (fixes Boxes 4, 5, 6)

### 6.1 Renamed taxonomy (self-describing; no medallion confusion)

v2's bronze/silver/gold borrowed a data-engineering term that means *data refinement stages*, not
document types. v3 names say what they hold:

```
context/
  schemas/     complaints.md  recalls.md  weekly_anomalies.md
               clusters.md  cluster_assignments.md  backtest_results.md
               # each: verbatim DESCRIBE output + grain + primary key + date column (from G0)
  routing/     example_questions.md   # question → expected route (also seeds eval cases)
               entities.md            # gazetteers + synonym map (brakes → SERVICE BRAKES)
               mandatory_filters.md   # e.g. always exclude rows with null date_received
               join_keys.md
  semantics/   metric_definitions.md  # "<name> = <expr>" formula-shaped, lint-enforced
               domain_glossary.md
               caveats.md             # data limitations Claude must disclose
               refusal_policy.md      # NEW — scope rules live in context, so ON/OFF eval
                                      #        measures refusal quality too
```

### 6.2 Versioned resources, not a blob (the one MCP property worth keeping)

```python
# src/qubot/context.py
class ContextResource(BaseModel):
    name: str            # "routing/entities.md"
    content: str
    sha256: str

def load_pack(route_id: str) -> tuple[list[ContextResource], str]:
    """Return (resources, context_version).
    context_version = sha256 over the sorted resource hashes — stamped into
    every Plan, report, and eval baseline. 'Eval passed against WHICH context?'
    is now always answerable."""
```

### 6.3 Explicit per-route context matrix + token budget

Asserted-but-unspecified in v2 ("filtered to the routed strategy"). Now a literal dict:

```python
CONTEXT_MATRIX: dict[str, list[str]] = {
    # route_id             → context files loaded (schemas/* for touched tables auto-included)
    "sql_aggregate":         ["routing/entities.md", "routing/mandatory_filters.md",
                              "semantics/metric_definitions.md"],
    "spikes_in_window":      ["routing/entities.md", "semantics/metric_definitions.md",
                              "semantics/caveats.md"],
    "similar_complaints":    ["routing/entities.md", "semantics/domain_glossary.md"],
    "cluster_themes":        ["routing/entities.md", "semantics/domain_glossary.md",
                              "semantics/caveats.md"],
    "backtest_proof":        ["semantics/metric_definitions.md", "semantics/caveats.md"],
    "spike_scan":            ["routing/entities.md", "semantics/metric_definitions.md"],
    "spike_before_recall":   ["routing/entities.md", "semantics/domain_glossary.md",
                              "semantics/caveats.md", "routing/join_keys.md"],
    "lead_time_scoreboard":  ["semantics/metric_definitions.md", "semantics/caveats.md"],
    "__refusal__":           ["semantics/refusal_policy.md"],   # loaded by policy.py
}

MAX_PACK_TOKENS = 3_000   # hard cap; caveats.md grows forever if nothing stops it.
                          # Truncation order: glossary → caveats → examples (schemas never cut).
```

### 6.4 `context_lint.py` — drift detection, not shape-checking (promoted into base)

v2 marked lint P2 while its own risk table called malformed context "silent degradation" — a
priority contradiction. v3 puts lint in the **base build** (Day 1 + wired into CI Day 6), and its
highest-value check is new:

```python
def lint_context() -> list[str]:
    """Violations (empty = pass):
    1. DRIFT (the check that matters): columns declared in context/schemas/*.md
       ==  information_schema.columns in the live DuckDB. Any mismatch fails.
       ~20 LOC. Converts 'context is a first-class artifact' from slogan to mechanism.
    2. Every schemas/*.md has grain / primary_key / date_column sections.
    3. Every routing/example_questions.md entry maps to a route in the registry or a playbook id.
    4. Every semantics/metric_definitions.md line is formula-shaped (`<name> = <expr>`).
    5. Every file referenced by CONTEXT_MATRIX exists.
    """
```

Run via `make context-check`; CI runs it before the eval (§10.5).

---

## 7. Agent core (fixes Box 3)

### 7.1 Honest framing (say this in the doc, the README, and the interview)

This is a **workflow with an LLM narration step**, not a reasoning agent. Reasoning was
*deliberately* moved out of the LLM into auditable code, because in a safety domain an unauditable
plan is a liability. Playbooks are pre-authored investigation paths chosen by scored keyword
match — the agent cannot construct a novel plan, and that ceiling is a feature at this scale.
Never claim it "reasons"; claim it is *fully auditable*.

### 7.2 Playbooks — executable spec (fixes `params_from` hand-waving + empty steps)

```python
# src/qubot/playbooks.py
class Bind(BaseModel):
    """Explicit data flow between steps. The ONLY supported reference form is
    <step_id>.rows[<row>].<field> plus an optional day offset. ~30 LOC resolver."""
    from_step: str
    field: str
    row: int = 0
    offset_days: int = 0

class Step(BaseModel):
    id: str
    retriever: str                       # must exist in RETRIEVERS registry
    params: dict = {}                    # static params (validated against the param model)
    bind: dict[str, Bind] = {}           # dynamic params pulled from earlier steps
    params_from_question: list[str] = [] # copy these fields from plan.filters into params
                                         #   if non-null (component/model/recall_id/…).
                                         #   Applied before bind:; a field already set by
                                         #   params or bind is NOT overwritten.
    on_empty: Literal["abort", "skip", "continue"] = "abort"

class Playbook(BaseModel):
    id: str
    description: str
    trigger_keywords: list[str]
    required_entities: list[str] = []    # used by specificity scoring (§7.3).
                                         #   OR-groups: "recall_id|model" counts as 1 if ANY
                                         #   member resolved by extraction.
    depth: Literal["fast", "deep"]
    steps: list[Step]
    synthesis: Literal["narrative", "table", "comparison"]
    max_evidence: int = Field(25, le=50)
```

**`on_empty` semantics (the gap that would have crashed the demo):**

| Value | Behavior |
|---|---|
| `abort` | Stop the playbook; return an **honest structured answer**: *"No recall matching '23V456000' in the backtest results — here's what I can tell you instead"* + suggestions. An abort-with-explanation is a feature; an unhandled `KeyError` in the demo is a disaster. |
| `skip` | Mark step skipped in `StepRecord`; downstream steps that `bind:` from it also skip. |
| `continue` | Proceed with the step's static `params` only (bind targets stay unset). |

**The three playbooks, v3 syntax:**

```yaml
# src/qubot/playbooks/spike_scan.yaml
id: spike_scan
description: "What's spiking this month?"
trigger_keywords: [spiking, surge, emerging, trending, "this month", "right now"]
required_entities: []
depth: fast
steps:
  - id: find_spikes
    retriever: spikes_in_window
    params: { min_zscore: 3.0, limit: 10 }        # window defaults to last 30d
    on_empty: abort                                # honest: "nothing is spiking"
  - id: top_evidence
    retriever: sql_aggregate
    bind:
      filters.component: { from_step: find_spikes, field: component, row: 0 }
      filters.model:     { from_step: find_spikes, field: model,     row: 0 }
    params: { group_by: [component, model], limit: 5 }
    on_empty: skip
synthesis: table
max_evidence: 20
```

```yaml
# src/qubot/playbooks/spike_before_recall.yaml
id: spike_before_recall
description: "Why did <component> spike before the <model> recall?"
trigger_keywords: [why, "before the recall", "lead up", "leading up", precede]
required_entities: ["recall_id|model"]      # OR-group: boosts specificity vs spike_scan
depth: deep
steps:
  - id: locate_recall
    retriever: backtest_proof
    params_from_question: [component, model, recall_id]
    on_empty: abort                          # "no matching recall in backtest results"
  - id: pre_recall_spikes
    retriever: spikes_in_window
    bind:
      date_from: { from_step: locate_recall, field: alert_date,  row: 0, offset_days: -90 }
      date_to:   { from_step: locate_recall, field: recall_date, row: 0 }
    params: { min_zscore: 2.5 }
    on_empty: continue                       # recall context still worth narrating
  - id: theme
    retriever: cluster_themes
    bind:
      date_from: { from_step: locate_recall, field: alert_date,  row: 0, offset_days: -90 }
      date_to:   { from_step: locate_recall, field: recall_date, row: 0 }
    on_empty: skip
  - id: sample
    retriever: similar_complaints
    bind:
      anchor_text: { from_step: theme, field: theme_label, row: 0 }
    params: { limit: 5 }
    on_empty: skip
synthesis: narrative
max_evidence: 25
```

```yaml
# src/qubot/playbooks/lead_time_scoreboard.yaml
id: lead_time_scoreboard
description: "What's our median lead time on recalls we caught?"
trigger_keywords: ["lead time", "how early", "median", caught, beat, scoreboard]
required_entities: []
depth: deep
steps:
  - id: scoreboard
    retriever: backtest_proof
    params: { only_caught: true }
    on_empty: abort
synthesis: table          # Phase-7 moat table; LLM writes a 2-sentence gloss only
max_evidence: 50
```

### 7.3 Router — collision-safe playbook matching (fixes trigger collisions)

*"Why is steering spiking this month?"* matches `spike_scan` ("spiking", "this month") **and**
`spike_before_recall` ("why"). v2's "first match" was undefined. v3 scoring:

```
score(playbook) = (# trigger keywords matched)
                + (# required_entities resolved by extraction)     # specificity bonus
Winner: highest score, minimum score 2. Ties or all-below-minimum → single-strategy routing.
Every routing decision records matched_triggers in the Plan (explainable, eval-checkable).

required_entities scoring: a plain entity (e.g. "recall_id") counts 1 if extraction resolved it.
An OR-group written "recall_id|model" counts 1 if ANY member resolved (not 1 per member) —
this keeps the `Filters` fields separate while letting a playbook require "a recall OR a model".
```

The eval includes **playbook-vs-playbook confusion cases** (v2 only measured
playbook-vs-strategy confusion) — see §10.3.

### 7.4 Policy gate — entity-aware (order fixed by §3)

Decision order, now with real inputs:

```
1. SCOPE   → refuse: out-of-domain / PII / future prediction / subjective opinion
             (rules sourced from context/semantics/refusal_policy.md)
2. DATA    → refuse: no table can support it (financial, weather, news)
3. ROUTE   → a playbook or retriever matches → proceed
4. FALLBACK→ in-domain + countable but unrouted → sql_aggregate
5. CLARIFY → required entity in Filters.missing AND surface is interactive → ask ONCE
             ("Which model did you mean — Bolt or Volt?"); digest surface → skip + note
```

Must-refuse set (unchanged from v2, all in the eval): PII ("who filed ODI …"), future
prediction, brand-verdict opinion, outside knowledge (news), out-of-domain (stock impact).

Refusals are still structured `QubotAnswer`s: `refused=true`, `reason_code`, `suggestions`.

### 7.5 Synthesis — verify → repair(1×) → verify → refuse (+ telemetry)

```python
def synthesize_with_repair(question, plan, evidence, ctx_pack) -> QubotAnswer:
    shown = merge_citable_ids(evidence)
    raw = call_claude(build_prompt(question, evidence, ctx_pack), SYSTEM, tag="qubot")
    report = safe_parse_json(raw)                # None on malformed JSON
    invalid = None if report is None else verify_citations(report, shown)
    if report is None or invalid:
        plan.repair = RepairRecord(
            invalid_ids=(["<unparseable>"] if report is None else invalid),
            source_retrievers=[e.retriever for e in evidence],   # WHERE hallucination
            succeeded=False)                                     # correlates — debugging gold
        # Malformed JSON and invalid citations share the one repair attempt.
        prompt = (reparse_prompt(raw) if report is None
                  else repair_prompt(report, invalid, shown))
        raw = call_claude(prompt, SYSTEM, tag="qubot_repair")
        report = safe_parse_json(raw)
        invalid = None if report is None else verify_citations(report, shown)
        plan.repair.succeeded = report is not None and not invalid
    if report is None:
        return refusal("synthesis_unparseable",
            "I couldn't produce a well-formed grounded answer, so I won't guess.")
    if invalid:
        return refusal("citation_unverified",
            "I couldn't ground this answer to specific complaints, so I won't guess.")
    return to_answer(report, evidence, plan)
```

`safe_parse_json` returns `None` (never raises) on malformed output — a malformed
generation is *more* common than an invented citation and must not crash the demo. Parse
failure consumes the single repair attempt with a "return valid JSON" prompt, then refuses
with `reason_code="synthesis_unparseable"`.

Max 2 LLM calls per question, ever (§3.2). Repair telemetry (invalid IDs + source retrievers)
is logged and emitted as a metric — after the demo goes sideways once, this distribution tells
you whether hallucination correlates with a specific evidence format.

### 7.6 `synthesis: comparison` — specified (was dangling in v2)

Comparison questions ("airbag complaints 2023 vs 2024") run `sql_aggregate` **twice** with the two
date ranges; **the SQL computes the deltas** (absolute + percent) in a third statement — Claude
narrates a table it is handed, arithmetic included. The non-negotiable rule survives comparison
mode intact.

---

## 8. Fast path — reframed as the skip-LLM trust tier (fixes Boxes 8/9)

### 8.1 The honest translation of the Kusto/Trino lesson

DuckDB has **no materialized views**, and at NHTSA scale (single-digit millions of rows) full
scans are already sub-second — a *performance* split over one file would be theater, and an
interviewer who knows DuckDB will see through it. The property that actually matters:

> **Fast path = the LLM is skipped entirely.** Deterministic answers rendered straight from SQL:
> zero synthesis cost, zero synthesis latency, zero hallucination surface.
> GitHub split engines by data recency; **we split paths by whether the question needs an LLM at all.**
> That is a *trust* tiering, and it captures the reference lesson at the principle level:
> match the machinery to the question's needs.

### 8.2 Mechanics

- `src/qubot/views.sql` defines **plain views** (`v_recent_90d_complaints`,
  `v_recent_90d_spikes`) — convenience + readability, no rebuild schedule to lie about.
- Router heuristic (unchanged): recency word + single metric + no "why" → `depth: fast`.
- Fast answers render from a template (`"142 SERVICE BRAKES complaints in the last 30 days
  (top model: BOLT, 37). Data as of 2026-06-28."`) with citable IDs listed. `route_kind="fast"`
  in the Plan. Cost: $0.00.
- Anything investigative, multi-entity, or "why" → deep path with synthesis.

### 8.3 `data_as_of` — staleness disclosure everywhere (new)

```python
# TTL cache (NOT @lru_cache(maxsize=1)): a long-lived API process would otherwise pin the
# first value forever and, after a re-ingest, disclose a WRONG staleness date — defeating the
# feature. Short TTL + an explicit invalidation hook the ingestion script calls on completion.
_DATA_AS_OF: tuple[date, float] | None = None   # (value, monotonic_expiry)
_DATA_AS_OF_TTL = 300  # seconds

def data_as_of() -> date:
    global _DATA_AS_OF
    now = time.monotonic()
    if _DATA_AS_OF is None or now >= _DATA_AS_OF[1]:
        value = _conn().execute("SELECT max(date_received) FROM complaints").fetchone()[0]
        _DATA_AS_OF = (value, now + _DATA_AS_OF_TTL)
    return _DATA_AS_OF[0]

def invalidate_data_as_of() -> None:      # called by the ingestion script post-run
    global _DATA_AS_OF
    _DATA_AS_OF = None
```

Stamped on **every** `QubotAnswer` (fast *and* deep) and printed in every report. NHTSA data has
ingestion lag regardless of path; an answer to "this week" that silently reflects a two-week-old
ingest is a lie of omission.

**Windows anchor to `data_as_of`, not wall clock (Part 4.1 #16):** default "last 30 days" /
"this month" windows are computed relative to `data_as_of`, not `today()`. On a stale ingest,
`today()`-anchored windows return empty → *"nothing is spiking"* is false reassurance. When
`today - data_as_of > 14d`, prepend a staleness warning to the answer.

---

## 9. Artifacts, proactive digest, observability

### 9.1 Markdown report per answer — `src/qubot/report_writer.py`

Every answer writes `reports/qubot/{YYYYMMDD-HHMM}_{slug}.md` containing: question, answer,
evidence tables, citations as NHTSA links, **the full Plan** (route, triggers, steps with row
counts, context resources with hashes, repair record), cost, latency, `data_as_of`,
`context_version`. The report IS the case-study artifact.

### 9.2 Weekly digest — `src/qubot/digest.py`

Scheduled GitHub Action runs a fixed playbook set (`spike_scan`, `lead_time_scoreboard`,
new-clusters check) through the **same** `agent.answer(surface="digest")` entry point, writes
`reports/qubot/digest_{week}.md`. Non-interactive surface: clarify steps auto-skip with a note.
**Opens a PR / writes a file — never auto-commits to `main`** (a self-writing repo looks
reckless, not impressive).

### 9.3 Per-question metrics (reuse Phase-9 `src/api/metrics.py`)

`qubot.latency_ms`, `qubot.cost_usd`, `qubot.route.<route_id>`, `qubot.citation_valid_rate`,
`qubot.refused`, `qubot.over_refusal_suspect` (refusal on a question that extraction fully
resolved — worth eyeballing), `qubot.repaired`, `qubot.repair_invalid_ids` (count),
`qubot.cache_hit`, `qubot.fast_path` (count). Plus one structured log line per question
containing the serialized Plan.

---

## 10. Eval v3 (fixes B4, B5, Box 7)

### 10.1 Two execution modes — the contradiction resolved

| Mode | Ground truth | LLM | Where |
|---|---|---|---|
| `--live` | `ground_truth_sql` against `data/nhtsa.duckdb` (never stale) | real (cache-first) | local only; REQUIRED before publishing numbers |
| `--offline` | `ground_truth_sql` against **committed fixture** `eval/qubot/fixtures/eval.duckdb` | recorded-response stub / Tier-1 cache | CI; zero API spend; reproduces from a clean clone (NFR8 now actually true) |

The fixture DB: ~5k deterministic rows sampled at G0 (real NHTSA rows, fixed seed), small enough
to commit, schema-identical by construction (drift lint runs against it too).

### 10.2 Case volume — statistically defensible gates

**≥60 cases = 20 seed cases × 3 paraphrases each.** At n=20, one flaky case moved routing
accuracy 5 points and the 95% citation gate couldn't even detect a single failure. Paraphrases
double as phrasing-robustness testing. Accuracy is reported **per tier** with case counts —
never a single headline number over a tiny n.

### 10.3 Tiers (two new)

| Tier | Contents |
|---|---|
| easy | single aggregate lookups |
| medium | one special retriever |
| hard | multi-step playbook |
| **vague** (NEW) | manager-phrasing ("how are brakes doing?") — must degrade *gracefully* to `sql_aggregate` fallback, not misfire into a wrong playbook |
| **confusion** (NEW) | playbook-vs-playbook collisions ("why is steering spiking this month?") — asserts the §7.3 scoring picks the right one |
| refuse | the must-refuse set |

### 10.4 Ship gates (three new rows)

| Metric | Gate | Notes |
|---|---|---|
| Routing accuracy | ≥ 85% | over n≥60; per-tier breakdown published |
| Citation-valid rate | ≥ 95% | deep path only (fast path has no citations to hallucinate) |
| Answer accuracy | ≥ 80% | **numeric extraction + tolerance** (parse numbers from the answer, compare within 0.5% — no brittle substring match on "1,234" vs "1234") |
| Refusal precision | ≥ 90% | must-refuse set correctly refused |
| **Over-refusal** (NEW) | ≤ 5% | valid-question set wrongly refused — an agent refusing 30% of legit questions passed every v2 gate |
| **Fast-path correctness** (NEW) | 100% | skip-LLM answers bypass synthesis, so citation/answer metrics never touch them; direct SQL-result assertions instead |
| **Latency** (NEW) | p50 ≤ 3s; fast ≤ 1.5s | NFR1 existed with no gate enforcing it |
| Regression vs `baseline.json` | 0 drops | baseline records the `context_version` it was measured against |

Determinism: any LLM-router fallback runs at **temperature 0** so routing is deterministic and
the N=3 trials measure only synthesis variance — not noise we introduced ourselves.

### 10.5 CI — `.github/workflows/qubot_eval.yml`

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
      - run: python -m src.qubot.context_lint                     # drift + shape, fails fast
      - run: python -m eval.qubot.run_eval --trials 3 --offline   # fixture DB, zero API spend
      - run: python -m eval.qubot.report --check-gates --baseline eval/qubot/baseline.json
```

### 10.6 Publish guard — placeholders cannot ship (new)

`report.py --publish` **refuses to write** `docs/qubot_eval.md` unless it renders from a real
`--live` results file (checked via a `mode: live` field + run timestamp inside the results JSON).
The v2 doc's placeholder ON/OFF table was a loaded gun — placeholder numbers that look exactly
like results have a way of surviving into READMEs, and one fabricated-looking table destroys the
credibility the table exists to build. Ten lines of guard code protect the whole story.

**Offline interim table:** `--publish-offline` may write a clearly labeled **OFFLINE CI** table
for PRs (fixture DB + stub narrator), but only after `--check-gates` passes (enforced internally).
Final v3 completion still requires replacing it with a **LIVE** table via `--publish`.

**Eval report hygiene:** offline eval sets `QUBOT_SKIP_REPORT=1` so the harness does not write
thousands of `reports/qubot/*.md` artifacts.

---

## 11. Roadmap — 6 days, P0 fixes IN the base (not bolted on)

| Day | Build | Exit criteria |
|---|---|---|
| **G0** (hours, not a day) | Schema-freeze checklist §2; pin `call_claude(tag=)` + `grounding.py`; sample the eval fixture DB | Every G0 box checked |
| **D1** | `schemas.py` (Plan/QubotAnswer/Filters/Evidence — item #1), `context/` all files from frozen DESCRIBE output, `context.py` (resources + matrix + token cap), `context_lint.py` (drift check) | Lint passes; `load_pack()` returns versioned resources |
| **D2** | `retrievers.py` registry + 5 retrievers (incl. `spikes_in_window`), `views.sql`, read-only conns, identifier allowlist, `data_as_of` | Each retriever returns `Evidence` w/ `citable_ids`; injection tests pass |
| **D3** | `extract.py` + gazetteers, `policy.py` (entity-aware), `router.py` (specificity scoring), `agent.py` v3 lifecycle, `ask.py` (auth+ratelimit inherited) + `cli.py`, `report_writer.py` | Flagship Q1 ("what's spiking?") answers end-to-end with a Plan in the report |
| **D4** | `playbooks.py` executor (bind resolver + on_empty) + 3 YAMLs, fast-path skip-LLM rendering, `synthesize.py` repair loop + telemetry, comparison mode | Flagship Q2 & Q3 answer end-to-end; abort path produces honest answers |
| **D5** | `eval/qubot/`: 60 cases across 6 tiers, runner (`--live/--offline`, N=3, temp 0), gates incl. over-refusal/fast-path/latency, `baseline.json` (with context_version), publish guard, real `--live` run → `docs/qubot_eval.md` | All 8 gates green; published table from a real run |
| **D6** | CI workflow, `digest.py` + schedule, per-question metrics, omnibox wiring, polish + buffer | CI green on a test PR touching `context/`; digest produces a briefing |

**Stop rules:** if time-boxed, D1–D5 is the shippable core (everything trust-critical is in it —
that was the point of moving P0 into the base). D6 items degrade gracefully: CI and digest are
story multipliers, not correctness fixes. **Nothing in D1–D5 is skippable.**

---

## 12. Cut / moved in v3 (and why)

| Item | v2 status | v3 decision | Reason |
|---|---|---|---|
| `session.py` multi-turn memory (U6) | P2 | **CUT** — replaced by **one-step follow-up** (solo-scale stretch, shipped) | Full chat sessions remain out of scope. `followup.py` + `plan_store.py` allow a single deterministic filter/param refinement from a prior `plan_id` (API) or in-memory answer (CLI). No multi-turn memory, no route re-invention on follow-up (`route_lock`). |
| `synthesis: comparison` | dangling (one example, no spec) | **Specified** (§7.6) | SQL computes deltas; Claude narrates. |
| "Interviewer/recruiter (meta-user)" persona | in personas table | **Moved to success metrics** | A persona table drives requirements; the interviewer drives none. |
| `context_lint.py` as separate P2 upgrade (U2) | P2, 0.5d | **Folded into base** (D1 + CI D6) | ~100 LOC; its own risk table called malformed context "silent degradation" while pricing the fix at the first-cut tier. Contradiction resolved in favor of the risk table. |
| Bronze/silver/gold naming | kept | **Renamed** `schemas/routing/semantics` | Medallion terms mean data refinement stages; spending interview minutes defending a naming choice is pure loss. |
| "Materialized recent views" | U5 | **Plain views + skip-LLM reframe** | DuckDB has no materialized views; the perf story was theater; the trust story is real. |
| Everything in v2 §12 scope-creep table | avoid | **Still avoid, unchanged** | LangChain/LangGraph, vector DBs, real MCP/Slack/Trino/Kusto, default text-to-SQL, multi-turn memory, fine-tuning, auth *rebuilding* (we inherit the existing API key + rate limit — that's reuse, not scope), streaming, auto-commit digests. |

---

## 13. File manifest (v3 final)

```
src/ai/
  claude_client.py      # EXISTING — extended with tag= (the ONE client; §1.1)
  grounding.py          # NEW — verify_citations, single implementation (§1.2)

src/qubot/
  __init__.py
  schemas.py            # Plan, Filters, Evidence, QubotAnswer, Citation — BUILD ITEM #1
  agent.py              # answer(question, *, surface, session-free) — 9-stage lifecycle §3
  extract.py            # deterministic entities: regex + gazetteers + synonym map
  policy.py             # entity-aware refuse/fallback/clarify gate (§7.4)
  router.py             # specificity-scored playbook match → strategy → fallback (§7.3)
  playbooks.py          # executor: bind resolver + on_empty semantics (§7.2)
  playbooks/
    spike_scan.yaml
    spike_before_recall.yaml
    lead_time_scoreboard.yaml
  retrievers.py         # registry + param models + allowlist + read-only conns (§5)
  views.sql             # plain views for fast path (§8)
  context.py            # ContextResource loader + CONTEXT_MATRIX + token cap (§6)
  context_lint.py       # drift check vs live DB + shape checks (§6.4)
  synthesize.py         # narrate → verify → repair(1x) → verify → refuse + telemetry (§7.5)
  report_writer.py      # markdown artifact w/ full Plan (§9.1)
  digest.py             # weekly proactive run via the same entry point (§9.2)
  cli.py                # python -m src.qubot.cli "question"

context/
  schemas/    complaints.md recalls.md weekly_anomalies.md clusters.md
              cluster_assignments.md backtest_results.md      # verbatim DESCRIBE from G0
  routing/    example_questions.md entities.md mandatory_filters.md join_keys.md
  semantics/  metric_definitions.md domain_glossary.md caveats.md refusal_policy.md

eval/qubot/
  cases.yaml            # ≥60 cases, 6 tiers (easy/medium/hard/vague/confusion/refuse)
  fixtures/eval.duckdb  # frozen ~5k-row fixture for offline CI (§10.1)
  fixtures/build_fixture.py  # NEW — regenerates eval.duckdb: ~5k real rows, fixed seed,
                        #        sampled from nhtsa.duckdb at G0. The fixture is committed but
                        #        was previously unreproducible — this makes it rebuildable when
                        #        the schema evolves.
  fixtures/recordings/  # NEW — recorded Claude responses for --offline (stub narrator).
                        #        How captured: a --record run against --live writes one JSON per
                        #        (prompt hash) here; --offline replays them (zero API spend).
  run_eval.py           # --live / --offline / --record, N=3 trials, temperature 0
  report.py             # --check-gates, --publish (with placeholder guard §10.6)
  baseline.json         # includes the context_version it was measured against
  results/

src/api/routes/
  ask.py                # POST /api/ask — inherits require_api_key + rate limit;
                        # replaces toy copilot at src/api/main.py:177-215

docs/
  qubot_eval.md         # published ON/OFF table — LIVE runs only, guard-enforced

reports/qubot/          # generated answer + digest artifacts

.github/workflows/
  qubot_eval.yml        # lint → offline eval → gates (§10.5)
  weekly_digest.yml     # scheduled digest (PR/file, never auto-commit to main)

Makefile                # NEW — targets referenced elsewhere: `make context-check`
                        #        (context_lint), `make eval-offline`, `make fixture`
                        #        (rebuild eval.duckdb via build_fixture.py)

# REUSED, NOT REBUILT: src/data/db.py (cache+ledger), src/api/metrics.py (Phase 9),
#                      existing require_api_key + slowapi limiter
# UNTOUCHED: everything in readmefile20/
```

---

## 14. Interview story v3 (updated for honesty + the reframes)

1. **"Is this an AI agent?"** → *"It's a grounded analytics workflow with an LLM narration step —
   and that's deliberate. I moved reasoning out of the LLM into auditable code because in a
   safety domain an unauditable plan is a liability. Every answer carries a Plan object: which
   policy decision fired, which triggers matched, every retriever call with row counts, which
   context files (by hash) shaped the narration. I can show you why it answered anything."*
2. **"How did you translate GitHub's Kusto/Trino split with one DuckDB?"** → *"GitHub split
   engines by data recency; I split paths by whether the question needs an LLM at all. Simple
   recency questions render deterministically from SQL — zero cost, zero hallucination surface.
   A performance split over one DuckDB file would have been theater; the trust split is real."*
3. **"What happens when the model cites a complaint that doesn't exist?"** → *"The verifier
   catches it against the exact evidence set; one bounded repair pass tells the model which IDs
   were invalid; if it still can't ground the claim, it refuses rather than guesses. And the
   repair telemetry logs which retriever's evidence format correlates with hallucinations — the
   failure is a debugging signal, not just a rejection."*
4. **"How do you know a context edit didn't silently break it?"** → *"Three mechanisms: a lint
   that diffs the declared schemas against the live database, a CI eval on any PR touching
   context or agent code against a committed baseline, and a context_version hash stamped into
   every answer and every baseline — so 'the eval passed against which context?' is always
   answerable."*
5. **"Where does SQL injection live in this design?"** → *"Not where people look. Values are
   bound parameters — trivial. The real surface is identifiers: group-by columns can't be bound,
   so they're validated against an allowlist derived from the same frozen schema files the
   context layer uses. Plus every connection is read-only, so even a miss has no write path."*
6. **"What did you cut, and why?"** → *"Multi-turn sessions — highest complexity-to-value ratio
   in the plan and one step down the chatbot slope; a performance-tiering story DuckDB couldn't
   honestly support; and an agent framework that would have replaced forty explainable lines
   with a dependency I'd have to apologize for. One-step follow-up shipped as a bounded stretch:
   deterministic filter tweaks only, `route_lock`, no chat memory."*

---

## 14.1 GitHub Qubot parity matrix (solo-scale = 100%)

| GitHub Qubot capability | Solo-scale implementation | Status |
|---|---|---|
| User surfaces (Slack, VS Code, CLI) | API + dashboard omnibox + `python -m src.qubot` CLI | **Done** (Slack/VS Code intentionally excluded) |
| Analytics agent | `agent.answer()` 9-stage workflow | **Done** |
| Context layer | Versioned `context/` + `CONTEXT_MATRIX` + 3k token cap | **Done** |
| Context agent / drift | `context_lint.py` + contribution templates | **Done** (no autonomous agent — lint + human PR workflow) |
| Eval framework | 72 cases, N=3, 9 gates, ablation sidecar | **Done** |
| Query routing | Playbook scoring + strategy + fast path | **Done** |
| Report artifacts | `reports/qubot/*.md` + index + optional PR bundle | **Done** |
| MCP / Trino / Kusto | Retriever registry with param schemas (MCP property only) | **Excluded by design** |

**Literal GitHub internal parity** is intentionally **not** a goal (Slack, real MCP, federated
multi-repo ingestion, Copilot Cloud). Solo-scale parity = **100%** when the matrix above is green.

---

## 15. PRD deltas (apply to `qubot_prd.md`; do not rewrite it)

1. §4 personas: remove "Interviewer/recruiter (meta-user)" row → add as a bullet under §11.
2. §6.1: delete FR16 (session follow-up — cut); FR17 (lint) becomes **P0**; FR12 rewritten:
   *"Fast path = deterministic skip-LLM answers over plain recent views, `data_as_of` stamped."*
3. §6.2: add NFR10 *over-refusal ≤5%*; NFR8 note: reproducibility via committed fixture DB.
4. §8: replace the flow block with §3 of this document (corrected order).
5. §10: milestones → this doc's §11 day plan; stop rule → "D1–D5 core, nothing skippable."
6. §13: OQ1 → closed, replaced by Gate G0 (§2). OQ4 → closed by the publish guard (§10.6).

---

*End of `qubot_extension_v3.md`. Build order: G0 → D1…D6 (§11). The trust chain —
extract → policy → plan → validated retrieval → verify → repair → refuse, with every answer
carrying its Plan, its context_version, and its data_as_of — is the product. Everything else
is packaging.*
