# Industrial Intelligence OS — Architecture (v2)

> Single source of truth for the system. This document is the contract that
> every code module, dashboard surface, and operational runbook is measured
> against. It is the response to Tasks 1–14 of the Board-Level Strategy &
> Build Plan. **Machine-learning components are explicitly out of scope for
> the v2 build**; every place they would normally sit is marked `// ML-DEFERRABLE`
> and exposes a deterministic, non-ML fallback so the loop is end-to-end
> runnable today.

---

## 0. Document Map

| §  | Maps to | Title                                                    |
|----|---------|----------------------------------------------------------|
| 1  | Task 1  | Company framing, category, naming, anti-pitch             |
| 2  | Task 2  | Problems we solve (Top-12) and wedge                      |
| 3  | Task 3  | The Ultimate Product: 3-plane model                      |
| 4  | Task 4  | Agent ecosystem (8 agents + 1 ledger)                    |
| 5  | Task 5  | Failure Graph: ontology, edges, schema, queries          |
| 6  | Task 6  | Digital Twin: Year-1 "Paper Twin" (no telemetry)         |
| 7  | Task 7  | Copilot experience                                       |
| 8  | Task 8  | Autonomous workflows + autonomy tier framework           |
| 9  | Task 9  | Moat design + data rights + benchmarking consent         |
| 10 | Task 10 | Competitive surface (integrate-don't-fight adapters)     |
| 11 | Task 11 | Data platform: the 5-layer architecture                  |
| 12 | Task 12 | Revenue streams & SKU model                              |
| 13 | Task 13 | Roadmap (month → 36)                                     |
| 14 | Task 14 | Brutal honesty: what is in and what is out               |
| A  | —       | Concrete: repo layout, API surface, event taxonomy       |
| B  | —       | Concrete: database schema (Failure Graph)                |
| C  | —       | Concrete: Agent SDK interfaces                           |
| D  | —       | Concrete: Action Ledger specification                    |
| E  | —       | Concrete: Autonomy Tier ladder & override semantics      |
| F  | —       | Concrete: Deployment topology                            |
| G  | —       | ML deferral manifest (what is stubbed, why, when)        |

---

## 1. Task 1 — Company Framing

**We are in the institutional-memory business.** Every industrial company
loses its most valuable asset daily: the knowledge of *why* things fail and
*what* fixed them. That knowledge lives in retiring technicians' heads,
closed tickets, and warranty PDFs nobody reads. We capture, structure, and
operationalize that memory.

* **Category created**: *Industrial Intelligence Layer* — a system of
  intelligence that sits above systems of record (SAP, Maximo, ServiceNow,
  Salesforce FSL). They store. We understand and act.
* **Product name (working)**: **Foreman**. The AI that runs the floor.
  (Candidates held: Causal, Tessel, Ironside.) Everything below is
  repository-name-agnostic — `quality-intelligence-pipeline` remains the
  code root; the product surface can be re-skinned without refactor.
* **Investor phrase**: "Agentic AIOps for the physical economy" / "the
  Palantir of failure data."
* **Customer phrase**: "It tells us why machines fail before our best
  engineer could — and it never forgets a failure we have ever seen
  anywhere in our fleet."
* **Anti-pitch rule** (loud): the company is the *Failure Graph*. Every
  feature must enrich the graph or it does not ship. "Workflow" alone is
  not the moat — the graph that the workflow feeds is.

### 1.1 What we are *not*

We are **not** a maintenance company, an analytics dashboard, a
predictive-maintenance IoT play, a parts marketplace, or a generic LLM
chatbot. The dashboard is a surface. The agents are a surface. The graph
is the company.

---

## 2. Task 2 — Top-12 Problems We Solve (Ranked)

Ranked by *impact × willingness-to-pay × data advantage*. This ranking
drives feature sequencing (Task 13) and the order in which agents ship
(Task 4).

| #  | Problem                                    | Primary buyer       | Primary agent | Data we need (already in schema) |
|----|--------------------------------------------|---------------------|---------------|----------------------------------|
| 1  | Repeat failures / no institutional RCA     | Head of Service     | RCA + Tech Copilot | tickets, products, components |
| 2  | Truck rolls that should not happen         | Head of Service     | Support Agent | tickets, customers               |
| 3  | Quality escapes traced too slowly          | Quality Director    | Quality Agent | tickets, batches, suppliers      |
| 4  | Warranty leakage                           | CFO                 | Warranty Agent | tickets, warranty claims         |
| 5  | First-time-fix rate                        | Head of Service     | Tech Copilot  | tickets, repairs, parts          |
| 6  | Parts inventory misallocation              | Ops Director        | Inventory Agent | tickets, parts, repairs         |
| 7  | Technician knowledge exodus                | Head of Service     | Tech Copilot  | tickets, technicians, repairs    |
| 8  | Supplier quality opacity                   | Procurement         | Supplier Agent (later) | batches, suppliers, tickets |
| 9  | Unplanned downtime                         | Ops Director        | Fleet Agent (later) | tickets, machines           |
| 10 | Service-to-revenue blindness               | CFO / Exec          | Executive Agent | tickets, customers, products   |
| 11 | Escalation chaos                           | Head of Service     | Support Agent | tickets                          |
| 12 | Energy / asset inefficiency drift          | (deprioritized)     | —             | —                                |

**Wedge sequence (Tasks 13.1–13.3)**: 1, 2, 3, 4 — these four need *only*
ticket + warranty + product data, which is the data we already ingest.

---

## 3. Task 3 — The Ultimate Product (V2): Three Planes

Foreman is a single product with **three planes** that share the same
graph and event stream. Every screen, every API response, and every
agent decision is one of the three.

```mermaid
flowchart TB
    subgraph UserPlane["USER PLANE — what people see"]
        UC[Support Console]
        TC[Technician Mobile Copilot]
        QE[Defect Cluster Explorer]
        EX[Cost-of-Failure Exec Console]
    end
    subgraph DecisionPlane["DECISION PLANE — what AI does"]
        AGT[Agent Mesh]
        TIER[Autonomy Tier Ladder]
        LED[Action Ledger]
    end
    subgraph KnowledgePlane["KNOWLEDGE PLANE — what AI sees"]
        FG[(Failure Graph)]
        EVT[Event Stream]
        MEM[Case + Org Memory]
        LLM[LLM Gateway Claude]
    end

    UserPlane -->|asks / approves| DecisionPlane
    DecisionPlane -->|reads / writes| KnowledgePlane
    KnowledgePlane -->|cited evidence| UserPlane
    UserPlane -->|outcomes + overrides| KnowledgePlane
```

### 3.1 The User Plane (per-role surfaces)

| Role            | Surface                | Primary jobs-to-be-done                                  |
|-----------------|------------------------|----------------------------------------------------------|
| Support Agent   | Triage Console         | Triage, draft reply, auto-dispatch, deflect truck rolls  |
| Field Tech      | Mobile Pre-Visit Brief | Diagnose, list parts, see similar repairs, log outcome   |
| Quality Eng.    | Cluster Explorer       | Spot same-batch failure clusters, open investigations     |
| Procurement     | Supplier Scorecards    | Rank suppliers by field-failure rate, normalized         |
| CFO             | Cost-of-Failure P&L    | See warranty leakage, cost-of-quality, ask plain English |
| Head of Service | Service Health         | Repeat-visit rate, first-time-fix, SLA breaches          |
| Exec            | Proactive Briefings    | "3 things you should act on this week"                    |

**Single omnibox everywhere** — one query box, role-aware context, returns
narrative + evidence cards + suggested next actions, every claim
click-to-verify (Task 7).

### 3.2 The Decision Plane (agents + autonomy)

* Eight named agents, each with a personnel file (mission, scope, ledger
  log, performance review). See Task 4.
* Three autonomy tiers — *Advisory*, *Approve-First*, *Autonomous* — with
  promotion rules based on override rate. See Task 8.
* Every action is written to the **Action Ledger** (Task 4.4) — immutable,
  signed, queryable. The ledger is the enterprise-sales weapon.

### 3.3 The Knowledge Plane (graph + memory + LLM)

* The **Failure Graph** (Task 5) is the substrate.
* The **Event Stream** (Postgres `LISTEN/NOTIFY` v1 → Redpanda v2) carries
  every state change.
* The **Case Memory** holds episodic investigations; the **Org Memory**
  holds "known issues" the copilot always consults.
* The **LLM Gateway** is the existing Claude client (cache + budget caps).

### 3.4 Design principle (read this before shipping a feature)

> *AI is a first-class employee with a personnel file.* Every agent has a
> name, a scope of authority, a decision log, and a performance review
> (accuracy vs. human override rate).

---

## 4. Task 4 — Agent Ecosystem

Each agent shares the Failure Graph as long-term memory, the Event Stream
as its nervous system, and the Action Ledger as its audit trail. The
**personnel file** of every agent is a row in the `agents` table
(Appendix B.7).

```mermaid
graph LR
    IN[Inbound Channel] --> SA
    SA[Support Agent] -->|structured ticket| FG
    SA -->|dispatch| SCH[Scheduler Agent]
    SA -->|parts| INV[Inventory Agent]
    SA -->|claim? optional| WA[Warranty Agent]
    SCH --> TC[Technician Copilot]
    TC -->|outcome| FG
    WA --> FG
    QA[Quality Agent] -->|cluster alert| FG
    QA -->|investigation case| QE
    EA[Executive Agent] -->|plain-English answer| FG
    RCA[RCA Agent] -->|hypothesis report| FG
    FG[(Failure Graph)]
    LED[(Action Ledger)]
    SA --> LED
    SCH --> LED
    TC --> LED
    WA --> LED
    QA --> LED
    EA --> LED
    RCA --> LED
```

### 4.1 Support Agent

* **Mission**: resolve or perfectly triage every inbound issue.
* **Inputs**: call / chat / email text, product registry, failure graph.
* **Outputs**: structured `ticket` row, drafted customer reply, dispatch
  request (if applicable).
* **Autonomy**: **Autonomous** (with confidence-gated fallback to
  *Approve-First*).
* **Performance review metric**: triage time, truck-roll deflection rate,
  customer-csat override rate.
* **What it does today (non-ML)**: regex/keyword-based symptom extraction
  + rule-based severity (keyword list + word count + prior-history score).
  `// ML-DEFERRABLE: replace with sentence-transformer classifier later.`

### 4.2 RCA Agent

* **Mission**: produce ranked causal hypotheses for any failure or
  cluster.
* **Inputs**: ticket cluster, batch/SKU/supplier metadata, history of
  resolved tickets on same component.
* **Outputs**: RCA report with evidence chain (e.g. "17 other units,
  same batch B-204, same component, all resolved by part swap X").
* **Autonomy**: **Approve-First** → **Autonomous** for high-confidence
  same-batch-same-component cases.
* **Performance review metric**: hypothesis precision, time-to-confirm.

### 4.3 Technician Copilot

* **Mission**: maximize first-time-fix.
* **Inputs**: ticket, machine history, similar repairs, parts availability.
* **Outputs**: diagnosis checklist, parts list, repair steps, cost
  estimate, warranty status.
* **Autonomy**: **Advisory only**. Trust is earned slowest here.
* **Performance review metric**: first-time-fix lift, parts-stockout
  rate, tech-suggestion override rate.

### 4.4 Warranty Agent

* **Mission**: adjudicate claims fast, catch leakage.
* **Inputs**: claim, repair history, failure graph, policy rules.
* **Outputs**: `approve | deny | investigate` recommendation with
  rationale + cited evidence.
* **Autonomy**: **Approve-First** → graduated to **Autonomous** for
  clear-cut cases once override rate < 5% over rolling 30 days.
* **Performance review metric**: $ leakage caught, false-positive rate
  (denied claims that should have paid).

### 4.5 Quality Agent

* **Mission**: detect emerging defect patterns within days, not weeks.
* **Inputs**: ticket stream, manufacturing lot data, supplier metadata.
* **Outputs**: cluster alerts, supplier scorecards, investigation cases.
* **Autonomy**: **Autonomous** for detection, **Approve-First** for
  opening a cross-supplier investigation case.
* **Performance review metric**: cluster-detection lead time (target:
  < 7 days), false-alert dismissal rate.

### 4.6 Inventory / Parts Agent

* **Mission**: right part, right depot, before failure.
* **Inputs**: predicted-failure list, depot stock levels, lead times.
* **Outputs**: pre-allocate and rebalance suggestions; auto-orders
  below a per-customer configurable `$` threshold.
* **Autonomy**: **Autonomous** under threshold; **Approve-First** above.
* **Performance review metric**: parts-stockout rate at dispatch time,
  working-capital idle days.

### 4.7 Scheduler Agent

* **Mission**: match tech skill + part + route to predicted job duration.
* **Inputs**: open tickets, technician outcome history, depot inventory.
* **Outputs**: ranked dispatch recommendations.
* **Autonomy**: **Approve-First** in v1; **Autonomous** after 90 days
  with override rate < 8%.
* **Performance review metric**: first-time-fix lift attributable to
  routing, average job-duration error.

### 4.8 Executive Agent

* **Mission**: answer any business question with evidence; proactively
  surface the 3 things leadership should act on this week.
* **Inputs**: full graph, full ledger, full event stream.
* **Outputs**: narrative + evidence cards + suggested next actions
  (Task 7 copilot).
* **Autonomy**: **Advisory** — no autonomous side effects, but every
  answer is auditable.
* **Performance review metric**: answer usefulness rating (thumbs), time
  to insight for known questions.

### 4.9 Deferred agents (named for the personnel file, built later)

Supplier Agent (month 12+), Fleet Agent (year 2+), Revenue Agent (year 2+).

### 4.10 The shared runtime

* `graph_query` — typed query against the Failure Graph.
* `sql_query` — aggregate SQL (DuckDB for hot aggregates, Postgres for
  canonical).
* `vector_search` — pgvector `description_vector` similarity (v1 cosine).
  `// ML-DEFERRABLE: vector embeddings come from sentence-transformers
  later; for v1 we precompute a hash-based pseudo-embedding so the column
  is never NULL and similarity is approximate but deterministic.`
* `tool_registry` — agent-callable external tools (parts API stub,
  scheduler API stub, email/Slack sender).
* `action_ledger.append(...)` — every action is logged before the side
  effect, not after.

---

## 5. Task 5 — The Failure Graph (the real moat)

The graph is the company. The graph is the moat. The graph is what
becomes uncopyable by month 36.

### 5.1 Ontology — node types

| Node        | Purpose                                                         | Key fields                                                   |
|-------------|-----------------------------------------------------------------|--------------------------------------------------------------|
| `Machine`   | A physical asset installed at a `Facility`                      | `serial`, `model_id`, `install_date`, `facility_id`          |
| `Model`     | A product design                                                | `name`, `manufacturer`, `category`                           |
| `Component` | A replaceable part-design within a model                        | `name`, `model_id`                                           |
| `Batch/Lot` | A manufacturing run that produced `Part` instances              | `code`, `supplier_id`, `mfg_date`                            |
| `Supplier`  | A vendor of components/batches                                  | `name`, `country`, `tier`                                    |
| `Part`      | A specific physical part instance (or SKU)                      | `sku`, `component_id`, `batch_id`                            |
| `FailureMode` | A semantic failure category (e.g. *Drum Bearing Friction*)    | `name`, `description`                                        |
| `Symptom`   | A semantic symptom (e.g. *Loud banging on spin*)                | `name`, `description`                                        |
| `RootCause` | A confirmed cause of a `FailureMode` (e.g. *coil thickness miscal*) | `name`, `description`, `confirmed_by` |
| `Repair`    | An action that resolved a failure                               | `steps`, `parts_used[]`, `outcome` (success/partial/fail), `time_minutes` |
| `Technician`| A human who performed `Repair`                                  | `name`, `skills[]`, `outcome_stats` (rolling)                |
| `Customer`  | A buyer                                                         | `name`, `segment`, `region`                                  |
| `Facility`  | A site where machines live                                      | `name`, `region`, `customer_id`                              |
| `Ticket`    | An event — a unit of work                                       | `code`, `opened_at`, `closed_at`, `severity`, `description`  |
| `WarrantyClaim` | An event — a $ claim                                | `ticket_id`, `amount`, `status` (paid/denied/pending), `policy_id` |
| `MultimodalEvidence` | A file (photo/video/audio) attached to a failure node | `node_type`, `node_id`, `mime`, `uri`, `captured_at` |

### 5.2 Edges (the labeled causal chains that are the moat)

```
Machine     -EXHIBITS->        Symptom
Symptom     -INDICATES->       FailureMode
FailureMode -CAUSED_BY->       RootCause
RootCause   -TRACES_TO->       Batch
RootCause   -TRACES_TO->       Supplier
Part        -PRODUCED_IN->     Batch
Batch       -SOURCED_FROM->    Supplier
Repair      -RESOLVES->        FailureMode
Repair      -USES_PART->       Part
Technician  -PERFORMED->       Repair       (weighted by rolling outcome)
Ticket      -REPORTS->         Symptom
Ticket      -OBSERVED_ON->     Machine
Ticket      -RESOLVED_BY->     Repair
WarrantyClaim -AGAINST->       Ticket
WarrantyClaim -GOVERNED_BY->   Policy
FailureMode -MITIGATED_BY->    Repair        (recommended action)
```

Edges are **labeled causal chains** (failure → cause → fix → outcome).
That is what ServiceNow cannot replicate, and why a competitor with 100
data scientists and no graph has nothing to ship.

### 5.3 Architecture (year 1, intentionally boring)

* **Postgres + pgvector** for nodes and edges.
* Edge tables (`machine_exhibits_symptom`, `failure_mode_caused_by_root_cause`,
  etc.) instead of Neo4j — we don't need traversal depth > 4 in year 1.
* Pre-materialized "same-batch-same-component" view
  `v_same_batch_alerts` is the **demo-closer** query (Task 13.4).
* `description_vector vector(384)` on `tickets` — populated with a
  deterministic pseudo-embedding in v1, real sentence-transformer
  embedding in v1.1 (`// ML-DEFERRABLE`).
* Graduate to a true graph DB only when traversal depth > 4 starts
  crushing Postgres query plans. Not before 10M nodes.

### 5.4 Moat-as-data

Every resolved ticket is a labeled causal edge that no competitor has.
After 36 months: a graph that answers questions OEMs cannot answer about
their own products. That is the moat.

### 5.5 Data rights (Task 9, baked in from contract #1)

* Every contract requires an opt-in **Benchmarking Consent** clause. The
  copy is in § 9.5 below and `docs/DATA_RIGHTS.md` (to be authored).
* Raw customer data is isolated per tenant (`tenant_id` is the first
  column of every table). Cross-tenant queries are opt-in, anonymized,
  and audited.

---

## 6. Task 6 — Digital Twin (Year 1 = "Paper Twin")

Full telemetry twins are a year-3 play. In v1, the twin is a **living
service record per machine** built from service data alone.

### 6.1 Paper-Twin fields (per Machine)

* `install_date`, `model_id`, `current_facility_id`
* `ticket_count_30d / 90d / 365d`
* `last_repair_at`, `parts_swapped[]`
* `health_score` = `f(age_days, ticket_count_365d, severity_365d, known_batch_risk)`
  (deterministic, no ML — see Appendix G.1)
* `top_failure_modes[]` (most frequent)
* `recommended_next_action` (rule-based, cites the relevant graph paths)

### 6.2 Year-2 (telemetry-lite)

Ingest whatever signals customers already export (error codes, run
hours, OEM cloud APIs). The same twin record grows new fields; the
health score becomes dynamic.

### 6.3 Year-3 (predictive twin)

Survival models for time-to-failure; simulation; fleet-level what-if.
Out of scope for v2.

---

## 7. Task 7 — Copilot Experience

The omnibox is the universal interaction. One query, one answer, every
claim click-to-verify.

### 7.1 Answer shape

```json
{
  "narrative": "AC compressor failures spiked 3.5x last week in the South region, isolated to batch B-204.",
  "evidence_cards": [
    {"type":"chart","title":"Daily compressor tickets, 30d","ref":"chart://compressor/30d"},
    {"type":"ticket_list","title":"Affected tickets","ref":"tickets://cluster/12","count":247},
    {"type":"graph_path","title":"Supplier -> Batch -> Component -> FailureMode","ref":"graph://path/..."}
  ],
  "citations": [
    {"claim":"3.5x baseline","evidence":"tickets://cluster/12#baseline"},
    {"claim":"Batch B-204","evidence":"graph://path/.."}
  ],
  "suggested_actions": [
    {"action":"open_quality_investigation","agent":"quality","confidence":0.91},
    {"action":"quarantine_batch","agent":"inventory","confidence":0.88,"requires_approval":true}
  ]
}
```

### 7.2 Retrieval (hybrid router)

The Copilot Router picks a strategy per question:

| Question class             | Strategy                                           |
|----------------------------|----------------------------------------------------|
| "How many / totals / rank" | SQL aggregate (DuckDB hot, Postgres cold)          |
| "Tickets like this one"    | Vector similarity over `description_vector`        |
| "Why is X failing"         | Graph traversal (pgvector + edge tables)           |
| "What should I do about X" | Plan -> retrieve -> synthesize with the LLM        |

### 7.3 Reasoning pattern

`plan -> retrieve -> synthesize -> cite`. Cache aggressively via the
existing `prompt_cache` table (DuckDB).

### 7.4 Memory

* **Session** — current conversation.
* **Saved investigations** — pinned, org-visible.
* **Org-level "Known Issues" registry** — the copilot *always* consults
  this before answering; if a known-issue matches, the answer is
  pre-populated.

### 7.5 The Magic Moment (engineer for this)

> *User:* "Why are AC compressor failures up this week?"
> *Copilot:* "This matches a pattern from 247 units in batch B-204.
> Root cause was confirmed 3 weeks ago — supplier Acme's coil thickness
> drifted 12% outside spec. Fix is part swap SKU-9410, ~22 minutes. Here
> is the procedure: [click]."

That moment closes the deal. Everything in the architecture exists to
make that sentence possible.

---

## 8. Task 8 — Autonomous Workflows + Autonomy Tier Framework

Autonomy is **earned**, not granted. Every agent starts in *Advisory*
and is promoted by override rate. Promotion criteria are written into
code and visible in the dashboard.

### 8.1 Autonomy Tier Ladder

| Tier            | Who decides | Override mechanism            | Promotion rule (default)                       |
|-----------------|-------------|-------------------------------|------------------------------------------------|
| **Advisory**    | Human       | Human must accept / reject    | n/a — default state                            |
| **Approve-First** | AI proposes, human signs | Approval queue; ledger row | < 8% override over rolling 30 days |
| **Autonomous**  | AI          | Human can undo within window  | < 3% override over rolling 60 days **and** >= 200 decisions |

**Demotion** is automatic and immediate on any compliance event
(PII leak, contract breach, customer complaint). Demotion is louder
than promotion.

### 8.2 Workflow priority (ROI / risk)

| #  | Workflow                                | v1 tier      | Target tier  | Override dashboard? |
|----|------------------------------------------|--------------|--------------|---------------------|
| 1  | Inbound triage + severity                | Autonomous   | Autonomous   | yes                 |
| 2  | Customer comms drafting                  | Autonomous   | Autonomous   | yes                 |
| 3  | Technician dispatch + scheduling         | Approve-First| Autonomous   | yes                 |
| 4  | Parts pre-ordering under $ threshold     | Autonomous   | Autonomous   | yes                 |
| 5  | Warranty adjudication                    | Approve-First| Autonomous   | yes                 |
| 6  | Quality investigation auto-open          | Autonomous   | Autonomous   | yes                 |
| 7  | Maintenance planning                     | (year 2)     | (year 2)     | n/a                 |

### 8.3 Override dashboard (the trust metric)

* Per-agent override rate over 7 / 30 / 90 days.
* Per-workflow approval latency.
* Per-tenant calibration (override rate per customer).
* Override reasons are tagged (free text + multi-select) and feed the
  training-flywheel of org memory.

### 8.4 The Action Ledger (Appendix D)

Every action — advisory, approve-first, autonomous — appends an
immutable `action_ledger` row *before* the side effect. This is the
enterprise-sales weapon: customers can audit "what did the AI do, when,
on whose data, and was the human override used." It is also the
training-data source for autonomy promotion.

---

## 9. Task 9 — Moat Design (compounding across years)

### 9.1 Year 0–2: Workflow + Data

* **Workflow moat** — be the system techs and support live in daily.
* **Data moat** — labeled outcomes: every ticket resolution writes
  outcome-weighted edges to the graph.

### 9.2 Year 3–5: Graph

* **Knowledge graph moat** — causal chains compound; switching cost
  becomes "you would lose your company's memory."

### 9.3 Year 5–10: Network

* **Network effect moat** — cross-customer benchmarking requires a
  Benchmarking Consent clause in **contract #1** or this moat dies.
  § 9.5 contains the clause text.

### 9.4 Earned-autonomy moat

Agent moat alone is weak (models commoditize). The defensible asset is
the **action ledger + earned-autonomy framework** — the per-customer
trust calibration that a generic agent vendor cannot replicate.

### 9.5 Multi-customer benchmarking data rights

| Right                            | Default | Notes |
|----------------------------------|---------|-------|
| Process your data to serve you   | Yes     | Core service |
| Anonymize + aggregate for your own benchmarks | Yes | In-app feature |
| Anonymize + aggregate for cross-customer indices | Opt-in | Benchmarking Consent clause required |
| Sell your data to third parties  | No      | Never |
| Train foundation models on your data | Opt-in | Separate clause |

### 9.6 Benchmarking Consent clause (must appear in contract #1)

> *Customer hereby grants Foreman a non-exclusive, royalty-free,
> revocable license to anonymize and aggregate Customer's service data
> with that of other Foreman customers for the purpose of producing
> cross-customer benchmark indices. Anonymization shall strip all
> personally identifiable information, customer names, machine serial
> numbers, and any other direct identifier; aggregation shall occur at
> no smaller than `(industry, component_category, model_year)` cohort
> level with k-anonymity ≥ 10. Customer may revoke this consent at any
> time with 30 days' notice; revocation does not affect prior benchmark
> publications. Foreman will not sell raw or re-identifiable customer
> data to any third party under any circumstances.*

---

## 10. Task 10 — Competitive Surface (integrate-don't-fight)

| Competitor         | Their strength     | Our attack                                        | Integration strategy                       |
|--------------------|--------------------|---------------------------------------------------|--------------------------------------------|
| ServiceNow         | Workflow           | Industrial causality                             | Read ServiceNow tickets via API; write back |
| Salesforce FSL     | Scheduling         | First-time-fix outcomes                           | iCal / webhook for dispatch updates        |
| IBM Maximo / SAP   | Systems of record  | UX + agentic layer                                | CSV / JDBC read; never the system of record |
| Siemens / GE       | OEM twins          | Vendor neutrality across mixed fleets             | OEM cloud API connectors (defer to year 2) |
| Palantir           | FDEs + ontology    | Turnkey product at 1/10 deployment time           | Compete head-on only for the graph itself  |

**How we land**: RCA / quality intelligence. No integration required —
CSV / API ingest, RCA out. **How we expand**: workflow. **How we
become irreplaceable**: the graph.

---

## 11. Task 11 — Data Platform Architecture (5 layers)

```mermaid
flowchart LR
    subgraph L1["L1 - Sources"]
        T[Tickets / CRM]
        W[Warranty / ERP]
        I[IoT Telemetry]
        C[CSV Uploads]
        E[Email / Chat / Call]
    end
    subgraph L2["L2 - Ingestion"]
        S[Event Stream: Postgres LISTEN/NOTIFY v1 / Redpanda v2]
        B[Batch ETL: Dagster v2+]
    end
    subgraph L3["L3 - Storage"]
        P[(Postgres + pgvector - canonical + graph)]
        D[(DuckDB - hot aggregates + prompt cache)]
        M[(MinIO/S3 - multimodal evidence)]
        A[(Iceberg/S3 - lakehouse, year 2)]
    end
    subgraph L4["L4 - Intelligence"]
        F[Feature Views]
        ML[Model Serving - ML DEFERRABLE]
        LLM[LLM Gateway Claude]
        G[Graph Query API]
        AG[Agent Mesh]
        AL[Action Ledger]
    end
    subgraph L5["L5 - Surfaces"]
        OC[Ops Console - per role]
        CO[Copilot Omnibox]
        MT[Technician Mobile]
        CA[Customer API]
    end
    L1 --> L2 --> L3 --> L4 --> L5
    L5 -->|outcomes + overrides| L2
```

**Year-1 stack (deliberately boring, this is the point)**: Postgres +
pgvector + DuckDB + MinIO/S3, FastAPI, one stream (Postgres `LISTEN/NOTIFY`
in v1; graduate to Redpanda in v2 once we have > 5 customers),
Claude via the existing gateway, no Kafka, no Feast, no Neo4j, no
Kubernetes sprawl.

**The single most important arrow in the diagram is the feedback edge
`L5 -> L2`** (outcomes + overrides). The whole product is a closed loop
on that arrow.

### 11.1 Storage decisions

* **Postgres + pgvector** is the canonical store (graph nodes, edges,
  tickets, claims, ledger, embeddings). Run as a single managed
  instance in v1; primary + read-replica in v2.
* **DuckDB** is the hot analytics + prompt cache (already in repo).
* **MinIO / S3** is multimodal evidence (photos, audio). Bucket
  isolation per tenant.
* **Iceberg on S3** is year-2 for the lakehouse; do not build it now.

### 11.2 Stream decision

* **v1** — Postgres `LISTEN/NOTIFY` for agent events.
  * Pros: zero new infra, transactional with the write, easy to replay
    via WAL.
  * Cons: throughput ceiling at ~10k events/min.
* **v2 (month 6+ or > 5 customers)** — Redpanda (Kafka-compatible, lower
  ops, no ZooKeeper).

### 11.3 Identity, auth, tenancy

* `tenant_id` is the first column of **every** table. No exceptions.
* Auth: bearer API key (already implemented) -> OIDC in v1.1 -> SSO/SAML
  in v2.
* Row-Level Security (RLS) on Postgres for tenant isolation in v1.1.

### 11.4 Observability

* Structured logs, sanitized (existing `sanitize_log`).
* Metrics: agent override rate (per workflow, per tenant), ingest
  latency, Claude cost, LLM cache hit rate.
* Tracing: OpenTelemetry from day 1; one span per agent decision.

### 11.5 Cost & budget

* Per-tenant Claude budget cap; daily global cap; circuit breaker.
* Cache everything: same prompt -> same hash -> cache hit. (Already
  built.)

---

## 12. Task 12 — Revenue Streams & SKU Model

| SKU                          | Buyer          | Pricing model                                | Year live | Description |
|------------------------------|----------------|----------------------------------------------|-----------|-------------|
| **Foreman Core**             | Head of Service | Per-tenant subscription + per-machine fee   | Now       | RCA + Triage + Copilot |
| **Foreman Copilot**          | Head of Service | Per-seat add-on                              | Now       | Executive + Tech Copilot surfaces |
| **Warranty Intelligence**    | CFO             | Performance: % of leakage recovered          | Now       | Performance-priced (easy yes) |
| **Quality Intelligence**     | Quality Director | Per-tenant subscription + alert-volume fee  | Now       | Same-batch alerts + supplier scorecards |
| **Technician Network**       | Head of Service | Per-tenant add-on                            | 12 mo     | Outcome-weighted routing + simulator |
| **Benchmarking Subscription** | Procurement / Exec | Annual subscription by tier (fleet / industry) | 24 mo | Anonymized failure-rate indices |
| **Supplier Scorecard API**   | Procurement / Suppliers | Two-sided (buyer free, supplier paid) | 24 mo     | Supplier-self-serve view |
| **Insurance Health Signal**  | Insurance partners | Per-asset-per-year feed                     | 24 mo     | Health scores as underwriting input |
| **Marketplace Take-Rate**    | Buyers + suppliers | % of GMV (parts)                          | 36 mo     | Only with density |
| **Uptime-as-a-Service Enablement** | OEM partners | % of uptime contract value              | 36 mo     | Foreman inside OEM uptime contracts |

**Realistic ARR mix at scale**: 60% platform subscriptions, 20%
warranty / quality performance fees, 20% data products.

**Contract clauses that protect the moat** (§ 9.6 above):

* Benchmarking Consent (network-effect moat).
* Multimodal evidence retention (graph moat).
* No-data-selling clause (defensibility / trust).
* Exit-assistance clause (reduces enterprise-friction; not a moat risk).

---

## 13. Task 13 — Roadmap (customer-first sequencing)

The roadmap is organized around one goal: **first paying customer, not
architectural completeness**. Every month must end with something a
Head of Service would pay for.

### 13.1 Buyer strategy

* **Primary buyer**: Head of Service / VP Service Operations. Pains:
  truck rolls, repeat visits, technician productivity, SLA breaches.
* **Secondary (expansion)**: Quality Director (same-batch alerts), CFO
  (warranty leakage, performance-priced), Operations Director.
* **Positioning**: "The institutional memory for industrial service
  operations. We learn why machines fail, which fixes work, and help
  every technician perform like your best technician."

### 13.2 Month 1 — minimum sellable loop

* Inbound support-ticket upload (CSV ingest with schema mapping).
* Severity classification (rule-based in v1; `// ML-DEFERRABLE`).
* Same-fleet cluster browser (deterministic grouping in v1; vector
  similarity in v1.1).
* AI RCA report with cited evidence.
* Wire the **Support Console** to this one flow; retire all other
  mock screens from the demo path.
* **Goal**: 1 design partner committed, demoable on their real CSV.

Sprints:

* **W1**: CSV upload + schema mapper + Postgres ingest.
* **W2**: Cluster browser API (rule-based grouping).
* **W3**: Severity classifier + RCA report generator (Claude + evidence
  template).
* **W4**: Wire dashboard to the flow; record the 3-minute demo;
  outreach to 10 prospects.

### 13.3 Month 2 — save the customer money

* Technician Copilot v1: pre-visit brief (diagnosis hypotheses, similar
  past repairs, parts list, cost estimate, warranty status).
* Warranty Intelligence v1: flag claims contradicted by failure
  history (recommend-only).
* **Goal**: a $ number the champion can take to their boss.

Sprints:

* **W5–W6**: Technician pre-visit brief (similar repairs + parts + cost
  estimate from cluster history).
* **W7–W8**: Warranty checker v1 (claim vs failure-history contradiction
  flags); first $-saved number for the champion.

### 13.4 Month 3 — first "wow" moat feature

* Failure Graph v1 (Postgres edge tables: machine -> component -> batch
  -> supplier -> failure mode -> repair -> outcome).
* **Same-Batch Alert** — "17 other units, batch B-204, same component
  failing." Demo-closer.
* Action Ledger schema locked now (retrofitting auditability is brutal).
* **Goal**: paid pilot conversation ($30–80K).

Sprints:

* **W9–W10**: Failure graph schema + backfill + same-batch alert
  endpoint.
* **W11–W12**: Action ledger + triage automation + override view;
  pilot proposal sent.

### 13.5 Month 6 — paid pilot live

* KPIs instrumented: triage time down, repeat-visit rate down,
  first-time-fix up, cluster-detection lead time down.
* **Benchmarking Consent** clause in every contract (year-5 moat
  decision).
* **Multimodal intake v0** — technicians attach photos to tickets;
  images stored against failure nodes (analysis later; library starts
  now).

### 13.6 Month 12 — 3–5 customers, $500K+ ARR

* Scheduler Agent with technician network intelligence (outcome-
  weighted skill ranking drives routing).
* Parts recommendations + Executive Copilot GA.
* **OEM Benchmarking v1** (moved up from year 3): intra-fleet and
  cohort benchmarks ("your first-time-fix is 12% below peer average")
  — executive-sellable.
* SOC 2 Type I; deployment automation.

### 13.7 Month 24 — autonomy + multimodal RCA

* Auto-adjudication for clear warranty cases; auto-dispatch with
  override metrics.
* Multimodal failure library active: photo / video / audio diagnosis.
* Telemetry-lite ingestion; dynamic health scores.
* **$3–5M ARR, raise Series A** on graph + autonomy metrics.

### 13.8 Month 36 — network effects + training flywheel

* Cross-customer benchmarking product. Supplier scorecards.
  Marketplace pilot.
* **AI Training Simulator** — new technicians train on interactive
  replays of historical failure cases from the graph.
* Category narrative: the Industrial Intelligence Layer.

---

## 14. Task 14 — Brutal Honesty

### 14.1 What is **in** v2

* The three-plane product model (User / Decision / Knowledge).
* The 8-agent ecosystem with personnel files, autonomy tiers, and the
  Action Ledger.
* The Failure Graph ontology, edge tables, and the same-batch-same-
  component query.
* The Paper Twin (no telemetry).
* The Copilot omnibox with hybrid retrieval and click-to-verify.
* The autonomy tier ladder and override dashboard.
* The data platform 5-layer architecture (Postgres + pgvector + DuckDB
  + MinIO; Redpanda later).
* Multi-tenant data isolation; OIDC-ready auth.
* Action Ledger as enterprise-sales weapon.
* Benchmarking Consent clause ready for contract #1.
* Revenue SKU model (10 named SKUs).
* Roadmap (month -> 36).
* Explicit ML deferral manifest (Appendix G).

### 14.2 What is **explicitly out** of v2

* All ML model training, inference, and selection.
  * No sentence-transformer embedding model in production code paths.
  * No DBSCAN, no Isolation Forest, no XGBoost.
  * No model registry, no feature store.
  * Deterministic, rule-based, non-ML fallbacks at every seam.
* Real-time IoT telemetry (year 2).
* Multimodal RCA models (year 2; storage only in v2).
* Predictive twin / survival models (year 3).
* Marketplace (year 4+).
* Native mobile apps (responsive web only).
* "Fleet analytics," "energy optimization," "predictive maintenance" as
  lead narratives.

### 14.3 What customers will pay for on day one (the 5)

1. AI support triage that deflects truck rolls (provable $ per
   dispatch avoided).
2. "Same batch / SKU failing elsewhere" alerts (quality early warning).
3. Technician pre-visit brief (first-time-fix lift).
4. Warranty leakage detection (CFO-sellable, performance-priced).
5. Plain-English copilot over their own service data with cited
   evidence.

### 14.4 The 5 moat features

1. Failure graph with outcome edges.
2. Action Ledger + earned-autonomy framework.
3. Cross-customer benchmark indices.
4. Technician-efficacy ranking.
5. Multimodal failure library (photo / video / audio evidence attached
   to graph nodes — storage in v2, analysis in year 2).

### 14.5 The one defining feature

> The **Failure Graph** — the compounding, queryable memory of why
> machines fail and what fixed them. Everything else is a surface on
> top of it.

---

# APPENDICES (concrete & buildable)

## A. Repository layout, API surface, event taxonomy

### A.1 Repository layout (proposed)

```
quality-intelligence-pipeline/
|-- pyproject.toml
|-- docker-compose.yml
|-- requirements.txt
|-- .env.example
|-- README.md
|-- docs/
|   |-- PRD_v2.md                  # already exists
|   |-- ARCHITECTURE.md            # this document
|   |-- AGENT_PERSONNEL.md         # agent missions & KPIs
|   |-- DATA_RIGHTS.md             # benchmarking consent + clauses
|   `-- RUNBOOKS/                  # per-workflow operational runbooks
|-- data/
|   |-- raw/                       # synthetic CSVs (existing)
|   |-- processed/                 # derived parquet/duckdb tables
|   `-- pipeline.db                # duckdb cache + prompt cache (existing)
|-- src/
|   |-- config.py                  # existing
|   |-- security.py                # existing
|   |-- api/
|   |   |-- main.py                # existing, extended (see A.2)
|   |   |-- schemas.py             # existing, extended
|   |   |-- deps.py                # NEW: auth, tenant, rate-limit
|   |   `-- routes/
|   |       |-- health.py          # NEW
|   |       |-- ingest.py          # NEW: CSV upload + schema map
|   |       |-- tickets.py         # NEW: list/get/close
|   |       |-- clusters.py        # NEW: cluster browser
|   |       |-- rca.py             # NEW: RCA report fetch/generate
|   |       |-- copilot.py         # existing, extended
|   |       |-- agents.py          # NEW: agent decisions + ledger view
|   |       |-- ledger.py          # NEW: action ledger query
|   |       |-- warranty.py        # NEW: claim adjudicate (recommend)
|   |       |-- quality.py         # NEW: cluster alerts + investigations
|   |       |-- inventory.py       # NEW: parts pre-allocate (stub)
|   |       |-- scheduler.py       # NEW: dispatch ranker (stub)
|   |       |-- executive.py       # NEW: top-3-this-week
|   |       `-- twin.py            # NEW: paper-twin read
|   |-- agents/                    # NEW: 8 named agents
|   |   |-- base.py                # Agent interface, decision lifecycle
|   |   |-- support.py
|   |   |-- rca.py
|   |   |-- technician_copilot.py
|   |   |-- warranty.py
|   |   |-- quality.py
|   |   |-- inventory.py
|   |   |-- scheduler.py
|   |   `-- executive.py
|   |-- graph/                     # NEW: failure graph
|   |   |-- ontology.py            # node/edge constants
|   |   |-- schema.sql             # node + edge tables (Appendix B)
|   |   |-- queries.py             # typed queries incl. same-batch alert
|   |   `-- views.sql              # pre-materialized views
|   |-- ledger/                    # NEW: action ledger
|   |   |-- schema.sql
|   |   |-- writer.py
|   |   `-- reader.py
|   |-- autonomy/                  # NEW: autonomy tier framework
|   |   |-- tiers.py               # tier definitions
|   |   |-- promotion.py           # override-rate-based promotion
|   |   `-- overrides.py           # override capture
|   |-- knowledge/                 # NEW: paper twin + features
|   |   |-- paper_twin.py          # health score (deterministic)
|   |   |-- features_views.py      # aggregate views
|   |   `-- known_issues.py        # org-memory "known issues" registry
|   |-- retrieval/                 # NEW: copilot router
|   |   |-- router.py              # strategy picker
|   |   |-- sql_retriever.py
|   |   |-- vector_retriever.py    # pgvector (pseudo-embed in v1)
|   |   |-- graph_retriever.py
|   |   `-- synthesis.py           # plan -> retrieve -> synthesize -> cite
|   |-- llm/
|   |   `-- claude_client.py       # existing
|   |-- data/
|   |   |-- db.py                  # existing (DuckDB)
|   |   |-- pg.py                  # NEW: Postgres + pgvector connection
|   |   |-- schema.sql             # existing (extended in Appendix B)
|   |   `-- ingest/
|   |       |-- csv_uploader.py
|   |       |-- schema_mapper.py
|   |       `-- graph_writer.py    # turns tickets into graph edges
|   |-- nlp/
|   |   `-- preprocessor.py        # existing
|   |-- ml/                        # exists; tagged ML-DEFERRABLE
|   |   `-- feature_engineering.py # existing (kept for v1.1)
|   `-- observability/             # NEW
|       |-- tracing.py
|       `-- metrics.py
|-- dashboard/                     # existing, extended
|   `-- src/
|       |-- routes/
|       |   |-- support.jsx
|       |   |-- technician.jsx
|       |   |-- quality.jsx
|       |   |-- executive.jsx
|       |   |-- ledger.jsx
|       |   `-- twin.jsx
|       `-- components/...
|-- tests/
|   |-- unit/
|   |-- integration/
|   `-- e2e/
`-- scripts/
    |-- generate_data.py           # existing
    |-- seed_graph.py              # NEW: backfill graph from tickets
    `-- run_eda.py                 # existing
```

### A.2 API surface (v2)

All routes are `/api/v1/...`. All routes require `X-API-Key` (existing)
plus `X-Tenant-Id` (v1.1). All responses are PII-safe by default.

| Method | Path                                  | Purpose                                  |
|--------|---------------------------------------|------------------------------------------|
| GET    | `/health`                             | Liveness                                 |
| POST   | `/api/v1/ingest/tickets`              | CSV / JSON ingest with schema mapping    |
| GET    | `/api/v1/tickets`                     | Paged, filterable ticket list            |
| GET    | `/api/v1/tickets/{id}`                | Single ticket + linked evidence          |
| POST   | `/api/v1/tickets/{id}/close`          | Close ticket; emits `ticket.closed` event |
| GET    | `/api/v1/clusters`                    | Cluster browser                          |
| GET    | `/api/v1/clusters/{id}`               | Cluster detail + evidence                |
| POST   | `/api/v1/rca/clusters/{id}`           | Generate RCA report (Claude)             |
| POST   | `/api/v1/copilot/ask`                 | Omnibox (existing, extended)             |
| GET    | `/api/v1/agents`                      | List agents + current tier + KPIs        |
| GET    | `/api/v1/agents/{name}/decisions`     | Per-agent decision log                   |
| POST   | `/api/v1/agents/{name}/override`      | Record a human override                  |
| GET    | `/api/v1/ledger`                      | Action ledger (filter by agent, workflow, tenant) |
| GET    | `/api/v1/ledger/{id}`                 | Single ledger row + cited evidence       |
| POST   | `/api/v1/warranty/claims/{id}/adjudicate` | Recommend approve/deny/investigate    |
| GET    | `/api/v1/quality/alerts`              | Same-batch + cluster alerts              |
| POST   | `/api/v1/quality/investigations`      | Open investigation case                  |
| GET    | `/api/v1/inventory/recommendations`   | Parts pre-allocate (stub)                |
| GET    | `/api/v1/scheduler/rank`              | Tech-rank for an open ticket (stub)      |
| GET    | `/api/v1/executive/brief`             | "3 things to act on this week"           |
| GET    | `/api/v1/twin/machines/{id}`          | Paper-twin read                          |
| GET    | `/api/v1/twin/machines/{id}/health`   | Health score + breakdown                 |
| GET    | `/api/v1/tenants/{id}/consents`       | Benchmarking / multimodal consent status |

### A.3 Event taxonomy (v1 stream)

```json
{
  "event_id": "uuid",
  "tenant_id": "uuid",
  "ts": "iso-8601",
  "actor": {"type": "agent", "name": "support"},
  "type": "ticket.closed",
  "subject": {"type": "ticket", "id": "TKT-4921"},
  "payload": {"severity": "Medium", "resolution": "swap_part"},
  "ledger_id": "uuid",
  "causation": ["ticket.opened:..."],
  "schema_version": 1
}
```

Topic prefixes:

* `ticket.*` — created, updated, closed, severity_changed
* `rca.*` — generated, confirmed, rejected
* `warranty.*` — claim_received, recommended, approved, denied
* `quality.*` — cluster_alert, investigation_opened, dismissed
* `inventory.*` — pre_allocate, restock
* `scheduler.*` — dispatched, completed, rescheduled
* `twin.*` — health_score_updated
* `ledger.*` — written, overridden, promoted, demoted
* `agent.*` — decision, override

In v1, each event is appended to `event_log` (Postgres) and `NOTIFY`-ed.
The LLM / agents / API subscribe via a single `EventBus` interface, so
swapping the transport to Redpanda in v2 is a one-file change.

---

## B. Database schema (the Failure Graph)

Builds on the existing `products / components / batches / tickets`
schema. Adds graph nodes, edges, ledger, agents, and Paper Twin.

```sql
-- 0. Tenancy
CREATE TABLE tenants (
    tenant_id   UUID PRIMARY KEY,
    name        TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 1. Customers / Facilities / Machines
CREATE TABLE customers (
    customer_id UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    name        TEXT NOT NULL,
    segment     TEXT,
    region      TEXT
);
CREATE TABLE facilities (
    facility_id UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    customer_id UUID NOT NULL REFERENCES customers(customer_id),
    name        TEXT NOT NULL,
    region      TEXT
);
CREATE TABLE machines (
    machine_id  UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    serial      TEXT NOT NULL,
    model_id    INTEGER NOT NULL REFERENCES products(product_id),
    facility_id UUID REFERENCES facilities(facility_id),
    install_date DATE,
    UNIQUE (tenant_id, serial)
);

-- 2. Failure knowledge (graph nodes)
CREATE TABLE symptoms (
    symptom_id  UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    name        TEXT NOT NULL,
    description TEXT
);
CREATE TABLE failure_modes (
    failure_mode_id UUID PRIMARY KEY,
    tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
    name            TEXT NOT NULL,
    description     TEXT
);
CREATE TABLE root_causes (
    root_cause_id UUID PRIMARY KEY,
    tenant_id     UUID NOT NULL REFERENCES tenants(tenant_id),
    name          TEXT NOT NULL,
    description   TEXT,
    confirmed_by  TEXT  -- 'agent' | 'human:user_id' | 'pending'
);
CREATE TABLE suppliers (
    supplier_id   UUID PRIMARY KEY,
    tenant_id     UUID NOT NULL REFERENCES tenants(tenant_id),
    name          TEXT NOT NULL,
    country       TEXT,
    tier          TEXT
);
-- batches already exist; add tenant_id + supplier FK
ALTER TABLE batches
    ADD COLUMN tenant_id UUID REFERENCES tenants(tenant_id),
    ADD COLUMN supplier_id UUID REFERENCES suppliers(supplier_id);
-- parts (SKU)
CREATE TABLE parts (
    part_id     UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    sku         TEXT NOT NULL,
    component_id INTEGER NOT NULL REFERENCES components(component_id),
    batch_id   INTEGER REFERENCES batches(batch_id),
    UNIQUE (tenant_id, sku)
);

-- 3. People
CREATE TABLE technicians (
    technician_id UUID PRIMARY KEY,
    tenant_id     UUID NOT NULL REFERENCES tenants(tenant_id),
    name          TEXT NOT NULL,
    skills        TEXT[]                          -- e.g. {'compressor','drum_bearing'}
);
CREATE TABLE users (                              -- dashboard / portal users
    user_id    UUID PRIMARY KEY,
    tenant_id  UUID NOT NULL REFERENCES tenants(tenant_id),
    email      TEXT NOT NULL,
    role       TEXT NOT NULL,                     -- 'support','tech','quality','exec','cfo','admin'
    UNIQUE (tenant_id, email)
);

-- 4. Tickets / Repairs / Claims
-- (tickets already exist; add tenant_id, vector, new FKs)
ALTER TABLE tickets
    ADD COLUMN tenant_id UUID REFERENCES tenants(tenant_id),
    ADD COLUMN symptom_id UUID REFERENCES symptoms(symptom_id),
    ADD COLUMN failure_mode_id UUID REFERENCES failure_modes(failure_mode_id),
    ADD COLUMN machine_id UUID REFERENCES machines(machine_id);
CREATE TABLE repairs (
    repair_id    UUID PRIMARY KEY,
    tenant_id    UUID NOT NULL REFERENCES tenants(tenant_id),
    ticket_id    INTEGER NOT NULL REFERENCES tickets(ticket_id),
    technician_id UUID REFERENCES technicians(technician_id),
    steps        TEXT,
    parts_used   UUID[],                          -- references parts(part_id)
    outcome      TEXT NOT NULL,                   -- 'success' | 'partial' | 'fail'
    time_minutes INTEGER,
    completed_at TIMESTAMPTZ
);
CREATE TABLE warranty_claims (
    claim_id   UUID PRIMARY KEY,
    tenant_id  UUID NOT NULL REFERENCES tenants(tenant_id),
    ticket_id  INTEGER NOT NULL REFERENCES tickets(ticket_id),
    amount     NUMERIC(10,2) NOT NULL,
    status     TEXT NOT NULL,                     -- 'pending'|'approved'|'denied'|'investigate'
    policy_id  UUID,
    decided_at TIMESTAMPTZ
);
CREATE TABLE policies (                          -- warranty policy rules
    policy_id  UUID PRIMARY KEY,
    tenant_id  UUID NOT NULL REFERENCES tenants(tenant_id),
    name       TEXT NOT NULL,
    rules_json JSONB NOT NULL
);

-- 5. GRAPH EDGES
CREATE TABLE edge_machine_exhibits_symptom (
    machine_id UUID NOT NULL REFERENCES machines(machine_id),
    symptom_id UUID NOT NULL REFERENCES symptoms(symptom_id),
    tenant_id  UUID NOT NULL REFERENCES tenants(tenant_id),
    first_seen TIMESTAMPTZ NOT NULL,
    last_seen  TIMESTAMPTZ NOT NULL,
    occurrences INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (machine_id, symptom_id)
);
CREATE TABLE edge_symptom_indicates_failure_mode (
    symptom_id     UUID NOT NULL REFERENCES symptoms(symptom_id),
    failure_mode_id UUID NOT NULL REFERENCES failure_modes(failure_mode_id),
    tenant_id      UUID NOT NULL REFERENCES tenants(tenant_id),
    weight         REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (symptom_id, failure_mode_id)
);
CREATE TABLE edge_failure_mode_caused_by_root_cause (
    failure_mode_id UUID NOT NULL REFERENCES failure_modes(failure_mode_id),
    root_cause_id   UUID NOT NULL REFERENCES root_causes(root_cause_id),
    tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
    weight          REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (failure_mode_id, root_cause_id)
);
CREATE TABLE edge_root_cause_traces_to_batch (
    root_cause_id UUID NOT NULL REFERENCES root_causes(root_cause_id),
    batch_id      INTEGER NOT NULL REFERENCES batches(batch_id),
    tenant_id     UUID NOT NULL REFERENCES tenants(tenant_id),
    weight        REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (root_cause_id, batch_id)
);
CREATE TABLE edge_repair_resolves_failure_mode (
    repair_id      UUID NOT NULL REFERENCES repairs(repair_id),
    failure_mode_id UUID NOT NULL REFERENCES failure_modes(failure_mode_id),
    tenant_id      UUID NOT NULL REFERENCES tenants(tenant_id),
    PRIMARY KEY (repair_id, failure_mode_id)
);
CREATE TABLE edge_technician_performed_repair (
    technician_id UUID NOT NULL REFERENCES technicians(technician_id),
    repair_id     UUID NOT NULL REFERENCES repairs(repair_id),
    tenant_id     UUID NOT NULL REFERENCES tenants(tenant_id),
    PRIMARY KEY (technician_id, repair_id)
);
CREATE TABLE edge_failure_mode_mitigated_by_repair (
    failure_mode_id UUID NOT NULL REFERENCES failure_modes(failure_mode_id),
    repair_id       UUID NOT NULL REFERENCES repairs(repair_id),
    tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id),
    PRIMARY KEY (failure_mode_id, repair_id)
);
CREATE TABLE edge_repair_uses_part (
    repair_id UUID NOT NULL REFERENCES repairs(repair_id),
    part_id   UUID NOT NULL REFERENCES parts(part_id),
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id),
    PRIMARY KEY (repair_id, part_id)
);

-- 6. MULTIMODAL EVIDENCE (storage now, analysis later)
CREATE TABLE multimodal_evidence (
    evidence_id UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(tenant_id),
    node_type   TEXT NOT NULL,    -- 'machine'|'failure_mode'|'repair'|'ticket'
    node_id     UUID NOT NULL,
    mime        TEXT NOT NULL,    -- 'image/jpeg'|'video/mp4'|'audio/wav'
    uri         TEXT NOT NULL,    -- s3://... or minio://...
    sha256      TEXT NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    captured_by UUID REFERENCES users(user_id)
);

-- 7. AGENT PERSONNEL FILES
CREATE TABLE agents (
    agent_name        TEXT PRIMARY KEY,         -- 'support','rca','technician_copilot',...
    mission           TEXT NOT NULL,
    scope             TEXT NOT NULL,
    current_tier      TEXT NOT NULL,            -- 'advisory'|'approve_first'|'autonomous'
    promoted_at       TIMESTAMPTZ,
    review_kpis_json  JSONB NOT NULL
);

-- 8. ACTION LEDGER (the enterprise weapon)
CREATE TABLE action_ledger (
    ledger_id    UUID PRIMARY KEY,
    tenant_id    UUID NOT NULL REFERENCES tenants(tenant_id),
    agent_name   TEXT NOT NULL REFERENCES agents(agent_name),
    workflow     TEXT NOT NULL,                 -- 'triage'|'warranty_adjudicate'|...
    tier_at_decision TEXT NOT NULL,             -- 'advisory'|'approve_first'|'autonomous'
    subject_type TEXT NOT NULL,                 -- 'ticket'|'claim'|'investigation'...
    subject_id   UUID NOT NULL,
    decision     JSONB NOT NULL,                -- structured decision payload
    rationale    TEXT,                          -- human-readable, cited
    citations    JSONB,                         -- list of evidence refs
    confidence   REAL,                          -- 0..1
    proposed_at  TIMESTAMPTZ NOT NULL,
    decided_at   TIMESTAMPTZ,                   -- when human signed off (if applicable)
    decided_by   UUID REFERENCES users(user_id),
    override     BOOLEAN NOT NULL DEFAULT FALSE,
    override_reason TEXT,
    outcome      JSONB                          -- recorded after side effect
);
CREATE INDEX ledger_tenant_ts     ON action_ledger (tenant_id, proposed_at DESC);
CREATE INDEX ledger_agent_workflow ON action_ledger (agent_name, workflow);
CREATE INDEX ledger_subject       ON action_ledger (subject_type, subject_id);

-- 9. ORG MEMORY — "known issues" registry
CREATE TABLE known_issues (
    known_issue_id UUID PRIMARY KEY,
    tenant_id      UUID NOT NULL REFERENCES tenants(tenant_id),
    title          TEXT NOT NULL,
    summary        TEXT NOT NULL,
    root_cause_id  UUID REFERENCES root_causes(root_cause_id),
    failure_mode_id UUID REFERENCES failure_modes(failure_mode_id),
    fix_repair_id  UUID REFERENCES repairs(repair_id),
    confidence     REAL NOT NULL,
    created_by     UUID REFERENCES users(user_id),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    status         TEXT NOT NULL DEFAULT 'active'  -- 'active'|'superseded'
);

-- 10. EVENT LOG (v1 transport)
CREATE TABLE event_log (
    event_id     UUID PRIMARY KEY,
    tenant_id    UUID NOT NULL REFERENCES tenants(tenant_id),
    type         TEXT NOT NULL,
    actor_type   TEXT NOT NULL,                 -- 'agent'|'user'|'system'
    actor_name   TEXT,
    subject_type TEXT,
    subject_id   UUID,
    payload      JSONB,
    ledger_id    UUID REFERENCES action_ledger(ledger_id),
    ts           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX event_tenant_ts ON event_log (tenant_id, ts DESC);

-- 11. CONSENTS (data rights)
CREATE TABLE consents (
    consent_id   UUID PRIMARY KEY,
    tenant_id    UUID NOT NULL REFERENCES tenants(tenant_id),
    kind         TEXT NOT NULL,                 -- 'benchmarking'|'multimodal_use'|'model_training'
    granted      BOOLEAN NOT NULL,
    granted_at   TIMESTAMPTZ,
    revoked_at   TIMESTAMPTZ,
    contract_ref TEXT
);

-- 12. PRE-MATERIALIZED VIEWS (the demo-closer)
CREATE OR REPLACE VIEW v_same_batch_alerts AS
SELECT
    b.batch_code,
    b.supplier_name,
    fm.name AS failure_mode,
    c.component_name,
    COUNT(DISTINCT t.ticket_id) AS ticket_count,
    COUNT(DISTINCT t.machine_id) AS unit_count,
    MAX(t.date) AS last_seen
FROM edge_failure_mode_caused_by_root_cause efrc
JOIN edge_root_cause_traces_to_batch ertb USING (root_cause_id)
JOIN batches b ON b.batch_id = ertb.batch_id
JOIN failure_modes fm ON fm.failure_mode_id = efrc.failure_mode_id
JOIN edge_symptom_indicates_failure_mode esifm ON esifm.failure_mode_id = fm.failure_mode_id
JOIN edge_machine_exhibits_symptom emes ON emes.symptom_id = esifm.symptom_id
JOIN tickets t
  ON t.machine_id = emes.machine_id
 AND t.failure_mode_id = fm.failure_mode_id
 AND t.batch_id = b.batch_id
JOIN components c ON c.component_id = t.component_id
GROUP BY b.batch_code, b.supplier_name, fm.name, c.component_name
HAVING COUNT(DISTINCT t.ticket_id) >= 5;     -- demo threshold

-- 13. PAPER-TWIN view (per machine)
CREATE OR REPLACE VIEW v_paper_twin AS
SELECT
    m.machine_id,
    m.tenant_id,
    m.serial,
    m.install_date,
    COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '30 day')  AS tickets_30d,
    COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '90 day')  AS tickets_90d,
    COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '365 day') AS tickets_365d,
    MAX(t.date) AS last_ticket_at,
    (
        LEAST(100,
            (
                30 * COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '30 day') +
                10 * COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '90 day') +
                 3 * COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.date >= now() - interval '365 day')
            )
        ) -
        GREATEST(0, 20 - EXTRACT(day FROM now() - m.install_date)::int / 30)
    )::int AS health_score                                    -- 0=bad, 100=good
FROM machines m
LEFT JOIN tickets t ON t.machine_id = m.machine_id
GROUP BY m.machine_id, m.tenant_id, m.serial, m.install_date;
```

### B.1 Same-Batch-Same-Component alert (the demo-closer query)

`SELECT * FROM v_same_batch_alerts ORDER BY ticket_count DESC LIMIT 10;`

### B.2 Notes on the schema

* `description_vector vector(384)` is retained on `tickets` (existing).
  In v1 it is populated with a deterministic hash-based pseudo-embedding
  so similarity works without an ML model. In v1.1 a sentence-transformer
  replaces it. See Appendix G.
* All edge tables are `(tenant_id, ...)` keyed first so RLS / multi-
  tenant isolation is a single predicate.
* All `*_id` columns are `UUID` for new tables; existing SERIALs are
  preserved to avoid migrations on synthetic data.

---

## C. Agent SDK — interfaces (the contract every agent implements)

```python
# src/agents/base.py
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

@dataclass(frozen=True)
class AgentContext:
    tenant_id: UUID
    actor: dict                # {'type':'user'|'agent'|'system','id':...}
    request_id: UUID

@dataclass(frozen=True)
class Decision:
    workflow: str
    tier: str                  # 'advisory'|'approve_first'|'autonomous'
    subject_type: str
    subject_id: str
    payload: dict[str, Any]
    rationale: str
    citations: list[dict]
    confidence: float

class Agent(Protocol):
    name: str
    mission: str
    scope: str
    current_tier: str

    def decide(self, ctx: AgentContext, subject: dict) -> Decision: ...
    def explain(self, decision_id: UUID) -> dict: ...
    def override(self, decision_id: UUID, reason: str, by: UUID) -> None: ...
```

Every agent writes its `Decision` to the Action Ledger **before** the
side effect, regardless of tier. The `LedgerWriter` is the only path
that touches external systems for non-advisory tiers.

---

## D. Action Ledger — specification

| Field             | Type            | Notes |
|-------------------|-----------------|-------|
| `ledger_id`       | UUID            | PK |
| `tenant_id`       | UUID            | Multi-tenant |
| `agent_name`      | TEXT            | FK -> `agents.name` |
| `workflow`        | TEXT            | `triage`, `warranty_adjudicate`, etc. |
| `tier_at_decision`| TEXT            | Which tier was active when decided |
| `subject_*`       | (type,id)       | What the decision is about |
| `decision`        | JSONB           | Structured decision payload |
| `rationale`       | TEXT            | Human-readable explanation |
| `citations`       | JSONB           | Click-to-verify evidence refs |
| `confidence`      | REAL            | 0..1, optional |
| `proposed_at`     | TIMESTAMPTZ     | Decision was made |
| `decided_at`      | TIMESTAMPTZ     | Human sign-off (if applicable) |
| `decided_by`      | UUID            | FK -> `users` |
| `override`        | BOOLEAN         | Was this overridden? |
| `override_reason` | TEXT            | Why |
| `outcome`         | JSONB           | Recorded after the side effect |

**Invariants** (enforced at write):

* For tier `autonomous`, `proposed_at == decided_at`.
* For tier `approve_first`, `decided_at >= proposed_at` and `decided_by`
  is non-null.
* `override` implies `override_reason` non-null.
* `confidence` is null iff the agent does not produce one.

**Queries the dashboard needs**:

* Override rate per agent per 7/30/90 days.
* Top override reasons per workflow.
* Per-customer calibration.
* Time-to-decision distribution per workflow.

---

## E. Autonomy Tier Ladder — promotion & demotion semantics

```python
# src/autonomy/tiers.py
TIERS = ["advisory", "approve_first", "autonomous"]

PROMOTE_RULES = {
    "approve_first": {"min_decisions": 200, "max_override_rate_30d": 0.08},
    "autonomous":    {"min_decisions": 500, "max_override_rate_60d": 0.03},
}

DEMOTE_ON = ["pii_leak", "contract_breach", "customer_complaint", "compliance_event"]
```

* **Promotion** runs nightly as a Postgres query against `action_ledger`.
* **Demotion** is triggered by any `DEMOTE_ON` event and resets the
  counter window.
* Promotion and demotion each write a `ledger.promoted` /
  `ledger.demoted` event — fully auditable.
* The override dashboard surfaces the current tier, days in tier,
  and a sparkline of override rate.

---

## F. Deployment topology (v1)

```mermaid
flowchart LR
    subgraph Edge
        LB[Nginx / Caddy - TLS, rate-limit, security headers]
    end
    subgraph App
        FE[Dashboard - Vite/React static]
        API[FastAPI - Uvicorn - 2 workers minimum]
    end
    subgraph Data
        PG[(Postgres + pgvector - Docker compose)]
        DDB[(DuckDB - file on volume)]
        MIO[(MinIO - Docker compose)]
    end
    subgraph External
        ANT[Anthropic Claude API]
    end
    LB --> FE
    LB --> API
    API --> PG
    API --> DDB
    API --> MIO
    API --> ANT
```

* One VPS to start (or one container per service in compose).
* `pg_dump` nightly; `pg_basebackup` weekly; WAL archived to S3.
* DuckDB file on the same volume; daily `COPY` to parquet in MinIO.
* MinIO bucket per tenant for multimodal evidence.
* TLS via Let's Encrypt; `Strict-Transport-Security` in prod
  (already in `main.py`).
* Backups: 7 daily, 4 weekly, 12 monthly (PITR where supported).

---

## G. ML deferral manifest (v2 ships without ML; here is exactly what is stubbed, why, and when it lands)

| Surface                         | v2 behavior (non-ML)                                  | v2.1+ replacement                          | Trigger to ship |
|---------------------------------|-------------------------------------------------------|--------------------------------------------|-----------------|
| `tickets.description_vector`    | Deterministic hash-based pseudo-embedding (384 dims)  | sentence-transformer (all-MiniLM-L6-v2)    | First 5 customers OR design partner asks |
| `clusters` (same-fleet grouping) | Group by `(product, component, batch_code, symptom)`   | DBSCAN over `description_vector`           | 1k+ tickets ingested |
| `severity` (Support Agent)      | Rule-based: keyword list + word count + prior history | XGBoost severity classifier                | 5k labeled tickets |
| `quality.alerts` (cluster velocity) | Rule-based: ticket count > baseline x 3, >= N tickets | Isolation Forest over daily counts     | 90 days of data |
| `executive.brief`               | Rule-based: top 3 anomalies by pre-defined rules      | LLM-rendered narrative over the same inputs | Always-on LLM, no model needed |
| `rca.report` evidence ranking   | Rule-based: same-batch edge, recurrence, recency      | LLM-rendered narrative (already LLM)       | LLM ships day 1 |
| `technician_copilot` similar-repair rank | Lexical overlap + recency                  | Vector similarity over repair `steps`     | 1k+ repairs |
| `scheduler.rank`                | Tech skill set exact-match + on-call status           | Outcome-weighted scoring from `repairs`    | 500+ repairs |
| `inventory.recommendations`    | Rule-based: stocked vs. most-used parts               | Predicted-failure-driven stocking          | 1k+ tickets |

### G.1 Deterministic health score (Paper Twin)

```
health_score = clamp(
    100
    - 30 * tickets_30d
    - 10 * tickets_90d
    -  3 * tickets_365d
    + max(0, 20 - age_years)
, 0, 100)
```

`age_years = (now - install_date).days / 365`. Tunable per tenant via
`paper_twin_config` (a JSONB column on `tenants`).

### G.2 Why we ship without ML

* The architecture is a **closed loop** (data -> AI decision -> human
  action -> outcome). The loop runs end-to-end with rules; ML is a
  quality upgrade, not a precondition.
* Every override is training data; we earn the right to ML by being
  used.
* The 5 features customers pay for on day one (Task 14.3) all work
  with rules + Claude narrative.

### G.3 What we measure even without ML

We instrument ML-grade metrics from day 1 so when ML lands, the
promotion to `autonomous` is automatic:

* Per-workflow override rate (target: 8% to `approve_first`, 3% to `autonomous`).
* Per-agent confidence calibration.
* Time-to-decision p50 / p95.
* "Deflection": $ saved per dispatch avoided (operational metric).

---

## H. What is the next thing to build (sequenced for the first 30 days)

1. `docs/ARCHITECTURE.md` (this file) — *done*.
2. `src/graph/schema.sql` + `src/graph/queries.py` + `seed_graph.py` —
   backfill edges from existing `tickets.csv`.
3. `src/ledger/{schema.sql,writer.py,reader.py}` — immutable ledger
   first; everything else reads from it.
4. `src/agents/{base.py,support.py,rca.py}` — the first two agents
   (Support + RCA) because they close the Month-1 loop.
5. `src/autonomy/{tiers.py,promotion.py,overrides.py}` — promotion
   logic runs nightly on the ledger.
6. `src/retrieval/{router.py,sql_retriever.py,vector_retriever.py,
   graph_retriever.py,synthesis.py}` — the copilot skeleton wired to
   the existing `/api/copilot/ask`.
7. `dashboard/src/routes/{support,quality,ledger,twin}.jsx` — wire
   surfaces; retire mock screens from the demo path.
8. `docs/AGENT_PERSONNEL.md` — every agent's mission, KPIs, promotion
   path.
9. `docs/DATA_RIGHTS.md` — Benchmarking Consent clause + opt-in
   copy.
10. `docs/RUNBOOKS/triage.md` — what the on-call does when an agent
    override rate spikes.

This sequence is the Month-1 plan from Task 13.2, in dependency order,
and ships behind a single demo path: *upload a CSV -> see clusters ->
read the RCA report -> see the same-batch alert -> close a ticket -> see
the ledger row appear*.

---

*End of Architecture v2.*
