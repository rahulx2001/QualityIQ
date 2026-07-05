# Master Index — readmefile20/

This folder is your complete how-to companion for **Master Plan v2** — one
guide per phase. The master plan (`../implementation_plan.md`) tells you
*what* and *why*; these guides tell you *exactly how*, step by step, with
runnable code, expected output, and self-tests. Total journey: ~20 weeks at
2–3 hours/day, from complete ML beginner to a deployed, backtested,
defensible AI quality-intelligence platform.

---

## The 11 guides

| # | Guide | Weeks | What it covers | Key artifact | Done when |
|---|---|---|---|---|---|
| 0 | `phase0_foundations.md` | 1–2 | Python, pandas, SQL via DuckDB, git, clean repo reset | Fresh `src/` you fully own + clean repo | You can answer list-vs-dict cold and do groupby in pandas *and* SQL |
| 1 | `phase1_ingestion.md` | 3–4 | Calling the NHTSA APIs: pagination, retries, idempotent ingestion into DuckDB | `src/ingestion/` + complaints & recalls in `data/nhtsa.duckdb` | One command re-downloads everything; complaints-per-month runs in SQL |
| 2 | `phase2_eda.md` | 5 | Distributions, time series, duplicates, missing values, plotting | `notebooks/01_eda.ipynb` with real findings | You can talk 10 minutes about quirks you personally found |
| 3 | `phase3_anomaly_detection.md` | 6–7 | First ML: z-score baseline → Isolation Forest spike detection | `src/ml/anomaly.py` + comparison chart | You can explain a z-score to a non-engineer |
| 4 | `phase4_embeddings.md` | 8–9 | Text → numbers: TF-IDF → sentence transformers, cosine similarity | `src/ml/embeddings.py` + similarity search demo | You can explain why embeddings beat TF-IDF on synonyms |
| 5 | `phase5_clustering.md` | 10–11 | Auto-grouping issues: KMeans → HDBSCAN, naming clusters by hand | `src/ml/clustering.py` + named cluster report | A stranger understands the defect landscape from your report |
| 6 | `phase6_severity_triage.md` | 12–13 | Classification: leakage, logistic regression → XGBoost, precision vs recall | `src/ml/severity.py` + honest eval report | You can explain precision vs recall with the fire-report example, no notes |
| 7 | `phase7_backtest.md` | 14–15 | **THE MOAT**: time-travel replay vs real recall dates, lead-time table | `src/backtest/engine.py` + the lead-time table | The table reproduces end-to-end with one command |
| 8 | `phase8_ai_analyst.md` | 16–17 | Claude RCA reports: grounding, citations, caching, cost ledger | `src/ai/analyst.py` + cost ledger | Every claim in a report clicks through to a real complaint |
| 9 | `phase9_product.md` | 18–19 | FastAPI, one-page dashboard, Docker, deploy, Sentry + Datadog | `src/api/` + `dashboard/` + live URL | Live URL works; `docker compose up` works from fresh clone; errors hit Sentry; Datadog shows traffic |
| 10 | `phase10_launch.md` | 20 | Results-first README, case study, demo video, outreach, interview prep, domain | Published case study + `docs/interview_prep.md` | Case study live, video up, first outreach sent, domain points at demo |

---

## How to use these guides

1. **Go in order. Never skip.** Each phase builds on the artifacts of the
   one before it. Phase 7's backtest needs Phase 3's alerts; Phase 9's API
   serves everything; Phase 10 sells it.
2. **The no-code-you-can't-explain rule.** If AI wrote it for you, re-type
   it, break it, and fix it before it counts. Interviewers probe.
   Unexplained code turns the project against you.
3. **Baseline before fancy.** Every ML phase starts with the simplest
   method that could work (z-score, TF-IDF, KMeans, logistic regression).
   Only move to the complex method after you've seen the simple one's
   limits with your own eyes — and can say so out loud.
4. **Pass the self-test before moving on.** Every guide ends with a
   self-test checkpoint (questions with answers at the end). Answer from
   memory, out loud. If you fail, redo the relevant day — moving on with
   gaps compounds.
5. **Check the Definition of Done.** Each guide has a checklist. All boxes
   ticked = phase complete. Anything less is "almost", and almost doesn't
   deploy.
6. **Use the interview checkpoints as you go.** Each guide includes the
   questions that phase earns you the right to answer. Rehearse them while
   the work is fresh; they become `docs/interview_prep.md` in Phase 10.

---

## Progress tracker

Mark phases here as you finish them (change `[ ]` to `[x]`).

| Phase | Guide | Started | Self-test passed | Done |
|---|---|---|---|---|
| 0 — Foundations | `phase0_foundations.md` | [ ] | [ ] | [ ] |
| 1 — Ingestion | `phase1_ingestion.md` | [ ] | [ ] | [ ] |
| 2 — EDA | `phase2_eda.md` | [ ] | [ ] | [ ] |
| 3 — Anomaly detection | `phase3_anomaly_detection.md` | [ ] | [ ] | [ ] |
| 4 — Embeddings | `phase4_embeddings.md` | [ ] | [ ] | [ ] |
| 5 — Clustering | `phase5_clustering.md` | [ ] | [ ] | [ ] |
| 6 — Severity triage | `phase6_severity_triage.md` | [ ] | [ ] | [ ] |
| 7 — Backtest (MOAT) | `phase7_backtest.md` | [ ] | [ ] | [ ] |
| 8 — AI analyst | `phase8_ai_analyst.md` | [ ] | [ ] | [ ] |
| 9 — Product | `phase9_product.md` | [ ] | [ ] | [ ] |
| 10 — Launch | `phase10_launch.md` | [ ] | [ ] | [ ] |

---

## The destination

When all eleven boxes are ticked, you can say — with a public link:

> **"My system flagged the emerging [component] failure pattern in [real
> vehicle] N days before NHTSA issued the official recall — here's the
> backtest across all recalls in my dataset, including the ones it missed."**

That sentence gets interviews. The 20 weeks of building it gets you through
them. Start with `phase0_foundations.md`.
