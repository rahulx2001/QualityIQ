# QualityIQ + Qubot — Flow overview

Static flow diagrams for understanding. For the **interactive** version, see
[`OPEN_FLOW_CANVAS.md`](OPEN_FLOW_CANVAS.md) (Cmd+P → `qualityiq-qubot-flow`).

---

## 1. System pipeline (build-time + runtime)

How data moves from NHTSA APIs through ML, the backtest moat, RCA, Qubot, and the product.

```mermaid
graph TD
    subgraph Ingestion
        A[NHTSA Complaints API] --> C[(data/nhtsa.duckdb)]
        B[NHTSA Recalls API] --> C
    end

    subgraph ML["ML Engine (Phases 3-6)"]
        C --> D[anomaly.py]
        C --> E[embeddings.py]
        E --> F[clustering.py]
        C --> G[severity.py]
    end

    subgraph Proof["Phase 7 — THE MOAT"]
        D --> H[backtest/engine.py]
        F --> H
        B --> H
    end

    subgraph Intelligence["Phase 8"]
        F --> I[ai/analyst.py]
        D --> I
        J[claude_client tag=] --> I
        K[grounding.py] --> I
    end

    subgraph Qubot["After Gate G0"]
        Q[qubot/agent.py] --> R[retrievers read-only]
        R --> C
        J --> Q
        K --> Q
    end

    subgraph Product["Phase 9"]
        H --> P[FastAPI + dashboard]
        I --> P
        Q --> P
    end

    P --> L[Phase 10 Launch]
```

**Key rule:** Qubot has **zero lines of code** until Gate G0 passes (`qubot_extension_v3.md` §2).

---

## 2. Qubot question lifecycle (9 stages)

Every question — API, CLI, or weekly digest — uses the same order (`qubot_extension_v3.md` §3).

```mermaid
flowchart TD
    Q[Question] --> S1[1 normalize]
    S1 --> S2[2 extract — no LLM]
    S2 --> S3[3 policy — refuse/fallback/clarify]
    S3 --> S4[4 route + 5 plan]
    S4 --> S6[6 execute retrievers]
    S6 --> S7[7 context pack]
    S7 --> S8{8 synthesize?}
    S8 -->|fast path| T[Template from SQL — LLM skipped]
    S8 -->|deep path| SYN[Claude narrates]
    SYN --> V[verify citations]
    V --> R[repair 1x if needed]
    R --> S9[9 emit QubotAnswer + report]
    T --> S9
    S3 -->|refused| S9
```

**Trust chain:** DB computes numbers → LLM narrates only → verify IDs → repair once → refuse rather than guess.

**Fast path:** recency + single metric + no "why" → `$0.00`, zero hallucination surface.

---

## 3. Build timeline (first step → last)

| When | What | Artifact |
|---|---|---|
| Wk 1–2 | Phase 0 Foundations | Clean repo, git, Python/SQL fluency |
| Wk 3–4 | Phase 1 Ingestion | `data/nhtsa.duckdb`: complaints, recalls |
| Wk 5 | Phase 2 EDA | `notebooks/01_eda.ipynb` |
| Wk 6–7 | Phase 3 Anomaly | `weekly_anomalies` |
| Wk 8–9 | Phase 4 Embeddings | similarity demo |
| Wk 10–11 | Phase 5 Clustering | named cluster report |
| Wk 12–13 | Phase 6 Severity | classifier + honest eval |
| Wk 14–15 | **Phase 7 Backtest** | **lead-time table (THE MOAT)** |
| Wk 16–17 | **Phase 8 RCA** | analyst + grounding (Qubot blocker) |
| Wk 18–19 | Phase 9 Product | live URL, Docker, observability |
| **G0** | Schema freeze | `context/schemas/*.md`, eval fixture |
| D1–D6 | Qubot build | 6 days per v3 §11 |
| Wk 20 | Phase 10 Launch | case study, video, outreach |

---

## 4. How QualityIQ and Qubot fit one project

| | QualityIQ core | Qubot |
|---|---|---|
| Timeline | 20 weeks (Phases 0–10) | G0 + 6 days after Phase 8 |
| Role | Primary — backtest is the moat | Secondary — ask-anything surface |
| Spec | `readmefile20/implementation_plan.md` | `qubot_extension_v3.md` |
| Dependency | None on Qubot | Imports Phase-8 `call_claude(tag=)` + `grounding.py` |

Both documents coexist; neither replaces the other.
