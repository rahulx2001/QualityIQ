# Dashboard Design — Foreman (Industrial Intelligence OS)

> The visible surface of the Failure Graph. Every screen renders
> agent decisions, the Action Ledger, or the Paper Twin. There are
> **no** hardcoded numbers, **no** mock data, **no** decorative charts.

---

## 0. Design principles

1. **One omnibox everywhere** (Task 7). The Copilot is in the
   topbar of every page. The user types in plain English; the
   answer renders inline as narrative + evidence cards + actions.
2. **Every claim is click-to-verify** (Task 7.1). A citation is
   never a string; it's a link to the ticket, the cluster, the
   cluster evidence, or the action ledger row.
3. **Every decision is auditable** (Task 4.4). The override
   dashboard is one click from any agent output. The tier badge
   is on every Decision Card.
4. **The demo path is one flow** (Task 13.2). Five screens:
   *Triage → Cluster → RCA → Same-Batch Alert → Ledger*. Every
   other screen is secondary.

---

## 1. The 7 user surfaces (Task 3.1)

Each surface is a React route. The active role drives the default
route, but the user can switch roles freely.

| Role | Route | Primary job-to-be-done |
|---|---|---|
| **Support** | `/triage` | Triage 30 tickets in 5 minutes; deflect 18% of truck rolls. |
| **Field Tech** | `/tech/:ticketId` | Pre-visit brief: 94% predicted failure, parts list, similar repairs. |
| **Quality Eng.** | `/quality` | Spot same-batch spike; open investigation case in one click. |
| **Procurement** | `/suppliers` | Supplier scorecards; field-failure rate by supplier, normalized. |
| **CFO** | `/cost` | Cost-of-failure P&L; ask "where is margin bleeding?" in plain English. |
| **Head of Service** | `/health` | Service health KPIs; SLA breaches; first-time-fix trend. |
| **Exec** | `/brief` | "3 things you should act on this week" + the omnibox. |
| **Operator** (internal) | `/agents`, `/ledger`, `/ml` | The trust metric, the decision log, the ML runtime status. |

---

## 2. The AppShell

```
┌──────────────────────────────────────────────────────────────────┐
│ ┌──────────┐  [🍞 Triage / AC-C700 / Motor]      [👤 Support]   │ ← Topbar
│ │ SIDEBAR  │ ┌────────────────────────────────────────────────┐ │
│ │          │ │  [🔍 Ask Foreman: "Why are AC failures up…"]   │ │ ← Copilot
│ │ Triage   │ └────────────────────────────────────────────────┘ │
│ │ Tech     │ ┌────────────────────────────────────────────────┐ │
│ │ Quality  │ │                                                │ │
│ │ ...      │ │              <ROUTE OUTLET />                   │ │
│ │          │ │                                                │ │
│ │          │ │                                                │ │
│ │ Recent   │ │                                                │ │
│ └──────────┘ └────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

- **Topbar**: breadcrumbs (page → context), role switcher, ML-status pill (green/amber/red), user.
- **Sidebar**: the 7 role surfaces + the operator surfaces, plus a "Recent investigations" rail (per role).
- **Copilot**: a sticky search box. Submit = POST `/api/v1/copilot/ask`. The answer renders as a slide-in panel.

---

## 3. The Triage Console (the demo's first screen)

This is the Support Agent's home. It is the **first user-visible
thing** in the architecture.

```
┌──────────────────────────────────────────────────────────────────┐
│  ┌─ INBOX ──────────────────┐  ┌─ TICKET TKT-2025000002 ─────────┐│
│  │                          │  │                                  ││
│  │ ● [MED] Drum noise - WM  │  │  FrostKing F800 / Thermostat    ││
│  │   West / Pune             │  │  Purchased 8 months ago          ││
│  │   just now  →             │  │  ─────────────────────────────  ││
│  │                          │  │                                  ││
│  │ ● [CRIT] Smoke from AC   │  │  "FrostKing not maintaining      ││
│  │   South / Chennai         │  │   set temperature. Ice cream     ││
│  │   2 min ago  →            │  │   melts while veggies freeze…"   ││
│  │                          │  │                                  ││
│  │ ● [LOW] Remote not pair. │  │  AI EXTRACTED (conf 0.40):     ││
│  │   North / Delhi           │  │  ─────────────────────────────  ││
│  │   4 min ago               │  │  • Symptoms:        (none)      ││
│  │                          │  │  • Severity:   Medium (0.63)    ││
│  │ ● [MED] Repeat drum       │  │  • Component:      Thermostat   ││
│  │   West / Mumbai           │  │  • Similar:     0 found          ││
│  │   6 min ago               │  │                                  ││
│  │                          │  │  ⚠ Needs dispatch: YES          ││
│  │ (load more)               │  │                                  ││
│  │                          │  │  AI-REPLY DRAFT                  ││
│  │                          │  │  ┌────────────────────────────┐ ││
│  │                          │  │  │ Thanks for reaching out…   │ ││
│  │                          │  │  │                            │ ││
│  │                          │  │  │ We've recorded that your  │ ││
│  │                          │  │  │ F800 is showing…           │ ││
│  │                          │  │  └────────────────────────────┘ ││
│  │                          │  │                                  ││
│  │                          │  │  RATIONALE (click-to-verify):   ││
│  │                          │  │  • crit:urgent, up:stopped…     ││
│  │                          │  │  • Similar (0): see ticket T-…  ││
│  │                          │  │                                  ││
│  │                          │  │  [✓ Approve & Close]            ││
│  │                          │  │  [✎ Override fields]            ││
│  │                          │  │  [✕ Reject — close as duplicate] ││
│  │                          │  │                                  ││
│  │                          │  │  ┌─ LEDGER ROW (live) ─────────┐│
│  │                          │  │  │  ledger_id: 30e788b0-…     ││
│  │                          │  │  │  tier:    advisory → ...    ││
│  │                          │  │  │  action_ledger/30e788b0     ││
│  │                          │  │  └────────────────────────────┘││
│  └──────────────────────────┘  └──────────────────────────────────┘│
└──────────────────────────────────────────────────────────────────┘
```

**Data flow:**
- Left rail: `GET /api/v1/tickets?limit=20&severity=Critical,Medium`
- Right panel (when a ticket is selected):
  1. Click triggers `POST /api/v1/agents/support/decide { ticket_id }`.
  2. Response renders the AI-extracted card, the reply, the rationale.
  3. "Approve & Close" → `POST /api/v1/tickets/{id}/close` (closes the ticket, writes the outcome to the ledger row).
  4. "Override" → opens a modal that posts to `POST /api/v1/agents/support/override?ledger_id=…`.

**Components used:** `KpiTile`, `TierBadge`, `SeverityChip`, `DecisionCard`, `EvidenceChain`, `OverrideButton`.

---

## 4. The Cluster Explorer (Quality's home)

```
┌──────────────────────────────────────────────────────────────────┐
│  ┌─ 🔥 SAME-BATCH ALERT (live) ──────────────────────────────┐ │
│  │  AC-C700 / PCB / South                                     │ │
│  │  96 tickets, 4.2× the 12-mo baseline (23/mo)              │ │
│  │  [Open investigation case →]    [Dismiss]   [details ↗]    │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  Filters: [Region ▾] [Severity ▾] [Window: 30d ▾]               │
│                                                                  │
│  ┌─ CLUSTERS ────────────────────────────────────────────────┐  │
│  │  (product/component/region/severity)   tickets   customers │  │
│  │  WM-X200 / Motor / South / Critical        303        303 │  │  ← click →
│  │  REF-F400 / Compressor / East / Critical    294        294 │  │  ← click →
│  │  AC-C700 / PCB / South / Critical           96         96 │  │  ← click →
│  │  AC-C700 / PCB / Central / Critical         94         94 │  │  ← click →
│  │  AC-C700 / PCB / West / Critical            93         93 │  │  ← click →
│  │  …                                                …         │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Selected: WM-X200 / Motor / South                               │
│  → renders <RCAReport cluster={…}/> below                       │
└──────────────────────────────────────────────────────────────────┘
```

**Data flow:**
- Banner: `GET /api/v1/quality/alerts?window_days=60&baseline_days=180`
- Cluster list: `GET /api/v1/clusters?limit=20`
- Cluster detail: `POST /api/v1/agents/rca/decide { cluster: {...} }` → renders the RCA Report.

---

## 5. The RCA Report

This is the **Magic Moment** screen — the one that closes deals.

```
┌──────────────────────────────────────────────────────────────────┐
│  Root-Cause Analysis                                              │
│  ─────────────────────────────────────────────────────────────── │
│  Cluster:  WM-X200 / Motor / South                               │
│  Tickets:  303     Customers: 303     Last seen: 2025-07-04      │
│                                                                   │
│  ┌─ NARRATIVE (Claude-rendered, click-to-verify) ────────────┐  │
│  │                                                            │  │
│  │  303 tickets on AquaWash X200 / Motor in South.            │  │
│  │  The most common successful fix on this product/component  │  │
│  │  is: Technician dispatched — issue fixed on-site.          │  │
│  │  This matches a known failure pattern in the service       │  │
│  │  history.                                                  │  │
│  │                                                            │  │
│  │  ⚑ Hypothesis: Batch-related defect (coil thickness miscal) │  │
│  │                                                            │  │
│  │  Recommended fix:    Technician dispatched — issue          │  │
│  │                      fixed on-site                         │  │
│  │  Confidence:         0.80                                  │  │
│  │  Tier:               [autonomous] (promote to autonomous?) │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌─ EVIDENCE CHAIN (click each link) ─────────────────────────┐  │
│  │  Cluster ref   →  cluster://WM-X200/Motor/South             │  │
│  │  Ticket T-0382 →  Similar past case: resolved by…           │  │
│  │  Ticket T-0119 →  Similar past case: resolved by…           │  │
│  │  Ticket T-2256 →  Similar past case: resolved by…           │  │
│  │  …                                                         │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                   │
│  [✓ Confirm root cause]   [✎ Reject — different cause]          │
│  ─────────────────────────────────────────────────────────────── │
│  ledger_id: 5b61e7b4-…   posted 2 min ago   [view in ledger →] │
└──────────────────────────────────────────────────────────────────┘
```

---

## 6. The Action Ledger (operator view)

```
┌──────────────────────────────────────────────────────────────────┐
│  Action Ledger            [agent: all ▾] [workflow: all ▾]       │
│  ─────────────────────────────────────────────────────────────── │
│  AGENTS                                                             │
│  ┌─ support ──────┐ ┌─ rca ──────────┐ ┌─ quality ────────┐    │
│  │ tier:autonom.  │ │ tier:approve1  │ │ tier:autonom.    │    │
│  │ 30d rate:  4%  │ │ 30d rate:  0%  │ │ 30d rate:  --    │    │
│  │ 200 decisions │ │ 12 decisions   │ │ 0 decisions      │    │
│  └────────────────┘ └────────────────┘ └──────────────────┘    │
│                                                                   │
│  RECENT DECISIONS (live, last 20)                                │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ support / triage        TKT-2025005397   2 min ago  ✓ ok  │  │
│  │   tier=advisory  conf=0.40  signals:crit:urgent…  →      │  │
│  │ rca / rca.cluster       WM-X200|Motor|S  4 min ago  ✓ ok  │  │
│  │   tier=approve1st  conf=0.80  narrative:"303 tickets…"  │  │
│  │ quality / quality.scan  —                 6 min ago  ✓ ok  │  │
│  │   tier=advisory  firing=5/20  top=AC-C700/PCB/South 4.2x │  │
│  │ support / triage        TKT-2025000103   7 min ago  ✗ OVER │  │
│  │   reason="Severity feels too low; engineering review"    │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                   │
│  Top override reasons:  (1) severity too low  (2) wrong component │
└──────────────────────────────────────────────────────────────────┘
```

---

## 7. The Copilot (the always-on omnibox)

Sticky in the topbar. Submits a question. Renders as a slide-in
panel from the right with the answer.

**Answer shape** (matches the API contract from § 7.1 of the arch):

```json
{
  "narrative": "AC compressor failures spiked 3.5× last week…",
  "evidence_cards": [
    {"type":"chart", "ref":"chart://compressor/30d", "label":"Daily compressor tickets, 30d"},
    {"type":"ticket_list", "ref":"tickets://cluster/12", "count":247},
    {"type":"graph_path", "ref":"graph://path/…", "label":"Supplier → Batch → Component"}
  ],
  "citations": [{"claim":"3.5× baseline", "evidence":"tickets://cluster/12#baseline"}],
  "suggested_actions": [
    {"action":"open_quality_investigation", "agent":"quality", "confidence":0.91},
    {"action":"quarantine_batch", "agent":"inventory", "confidence":0.88, "requires_approval":true}
  ]
}
```

**Renders as:**

```
┌─ Copilot ──────────────────────────────────────┐
│ "Why are AC failures up this week?"            │
│                                                 │
│  3.5× spike vs. baseline. The cluster is        │
│  isolated to AC-C700 / PCB in the South         │
│  region. Root cause was confirmed 3 weeks       │
│  ago.                                           │
│                                                 │
│  [📈 chart] [🎫 247 tickets] [🔗 graph path]   │
│                                                 │
│  SUGGESTED ACTIONS                               │
│  → Open quality investigation (conf 0.91)       │
│  → Quarantine batch (conf 0.88, approve-first)  │
└─────────────────────────────────────────────────┘
```

The Copilot calls `POST /api/v1/copilot/ask` (existing) for v1, and
upgrades to `POST /api/v1/agents/executive/decide` in v1.1.

---

## 8. The component vocabulary

| Component | Purpose | Used in |
|---|---|---|
| `AppShell` | Topbar + sidebar + role switcher + outlet | App |
| `CopilotOmnibox` | The always-on question box | Topbar |
| `CopilotAnswerPanel` | Renders narrative + evidence cards + actions | Copilot |
| `DecisionCard` | Renders an agent Decision (payload + citations + tier) | Triage, RCA, Quality |
| `EvidenceChain` | Click-to-verify list of citations | DecisionCard, RCA |
| `TierBadge` | `[autonomous]` / `[approve-first]` / `[advisory]` | DecisionCard, AgentConsole |
| `SeverityChip` | `Low` / `Medium` / `Critical` colored chip | Tickets, Clusters |
| `KpiTile` | Single-number KPI with trend | Health, Exec, ClusterExplorer |
| `OverrideButton` | "Override → reason → POST" | DecisionCard, Ledger |
| `OverrideRateSparkline` | 7/30/90-day sparkline of override rate | AgentConsole |
| `AgentPersonnelCard` | Mission, scope, current tier, KPIs | AgentConsole |
| `ClusterTable` | Sortable/filterable list of clusters | ClusterExplorer |
| `QualityAlertBanner` | The same-batch alert ribbon | ClusterExplorer, Triage |
| `LedgerRow` | One row of the action ledger with tier + override | Ledger |
| `RcCopy` | Renders the agent's drafted reply (editable textarea) | Triage |

---

## 9. The data layer

- **TanStack Query** for every API call. Cache invalidates when
  an agent writes a ledger row (so the override rate refreshes).
- **No global state for agent decisions** — they live in the
  ledger and are queried. The UI is a view over the ledger.
- **Optimistic updates** for the "Approve & Close" button — the
  ticket moves out of the inbox immediately, then the API
  confirms.

```js
// hooks/useAgentDecide.js
export function useAgentDecide(agentName) {
  return useMutation({
    mutationFn: (subject) => api.post(`/api/v1/agents/${agentName}/decide`, subject),
    onSuccess: () => {
      queryClient.invalidateQueries(['ledger']);
      queryClient.invalidateQueries(['override-rate']);
    }
  });
}
```

---

## 10. The styling

The existing `theme.css` and `tokens.json` define the design
language. We **reuse it** and add new component classes on top.
The new dashboard does NOT introduce a competing design system.

- **Color**: dark-first, navy + amber accent (existing tokens).
- **Spacing**: 4px grid (existing).
- **Radius**: 8px cards, 4px chips, 16px modals.
- **Type**: Inter + JetBrains Mono (existing).
- **Motion**: 200ms ease-out for state changes.

---

## 11. The demo path (5-screen recording)

| Step | Screen | What the user does | What the API does |
|---|---|---|---|
| 1 | `/triage` | Clicks a critical ticket | `POST /api/v1/agents/support/decide` |
| 2 | `/quality` | Looks at the same-batch alert banner | `GET /api/v1/quality/alerts` |
| 3 | `/quality?cluster=…` | Clicks a cluster | `POST /api/v1/agents/rca/decide` |
| 4 | `/triage` again | "Approve & Close" | `POST /api/v1/tickets/{id}/close` |
| 5 | `/ledger` | Sees the new row | `GET /api/v1/ledger?subject_id=…` |

This 3-minute recording is the Month-1 deliverable.

---

## 12. What to retire from the existing dashboard

Per the architecture (Task 13.2): "retire all other mock screens
from the demo path." The following existing screens should be
hidden or removed behind a feature flag (kept for marketing
visuals, not for the demo):

- The 3D globe (Globe.jsx) — keep as a marketing easter egg on
  the marketing site, not in the product console.
- The Kanban / Calendar / Wizard / DataTables pages — not in
  the demo path; they don't earn the graph.
- The CRM / Trend Analysis / Predictor mock screens — replaced
  by the live agent surfaces.

The two surfaces we **keep** from the existing build:
- The design tokens (`theme.css`, `tokens.json`, `theme.ts`) —
  they're the design system.
- The icon vocabulary (lucide-react) — already in `package.json`.

---

## 13. The file layout

```
dashboard/src/
├── App.jsx                              ← root, Router + QueryClientProvider + AppShell
├── main.jsx                             ← existing
├── lib/
│   ├── api.js                           ← fetch wrapper, X-API-Key header
│   ├── queryClient.js                   ← TanStack Query
│   └── utils.ts                         ← existing
├── theme/                               ← existing
├── components/
│   ├── AppShell.jsx
│   ├── Topbar.jsx                       ← rewrite
│   ├── Sidebar.jsx                      ← rewrite (per-role nav)
│   ├── RoleSwitcher.jsx
│   ├── CopilotOmnibox.jsx
│   ├── CopilotAnswerPanel.jsx
│   ├── DecisionCard.jsx
│   ├── EvidenceChain.jsx
│   ├── TierBadge.jsx
│   ├── SeverityChip.jsx
│   ├── KpiTile.jsx
│   ├── OverrideButton.jsx
│   ├── OverrideRateSparkline.jsx
│   ├── AgentPersonnelCard.jsx
│   ├── QualityAlertBanner.jsx
│   ├── LedgerRow.jsx
│   ├── LoadingState.jsx
│   ├── EmptyState.jsx
│   └── ui/                              ← shadcn primitives
├── routes/
│   ├── TriageConsole.jsx                ← /triage (Support)
│   ├── TechnicianBrief.jsx              ← /tech/:ticketId
│   ├── ClusterExplorer.jsx              ← /quality
│   ├── RcaReport.jsx                    ← /rca (modal/panel on cluster)
│   ├── SupplierScorecards.jsx           ← /suppliers
│   ├── CostOfFailure.jsx                ← /cost
│   ├── ServiceHealth.jsx                ← /health
│   ├── ExecutiveBrief.jsx               ← /brief
│   ├── AgentConsole.jsx                 ← /agents
│   ├── ActionLedger.jsx                 ← /ledger
│   ├── MlStatus.jsx                     ← /ml
│   └── Settings.jsx                     ← /settings
└── hooks/
    ├── useTickets.js
    ├── useClusters.js
    ├── useQualityAlerts.js
    ├── useAgentDecide.js
    ├── useAgentOverride.js
    ├── useAgents.js
    ├── useLedger.js
    ├── useOverrideRate.js
    └── useMlStatus.js
```

---

## 14. The 3 demo-critical routes I'll build first

1. **`/triage`** — the Support Agent's home. Live ticket list, AI
   panel, draft reply, override button. Closes Month-1 step 1.
2. **`/quality`** — the Cluster Explorer. Same-batch alert banner
   + cluster list + RCA drilldown. Closes Month-1 step 2.
3. **`/ledger`** — the Action Ledger. Live decisions, override
   rate, tier badges. Closes Month-1 step 3 (the audit
   weapon).

After those, the next 4 routes are: `/agents`, `/cost`,
`/health`, `/tech/:id`. The marketing-facing pages (calendar,
wizard, etc.) stay parked behind a feature flag.
