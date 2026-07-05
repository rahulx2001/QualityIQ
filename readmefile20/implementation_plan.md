# AI Product Quality Intelligence Platform — Master Plan v2

> **v1 of this plan is archived at `docs/archive_implementation_plan_v1.md`.**
> v2 is a fundamental upgrade: real government data instead of synthetic data, a
> backtesting engine that *proves* the system works, and a learn-while-building
> structure that takes you from ML beginner to defensible ML engineer.

---

## 1. The One-Sentence Business Story

> *"Manufacturers lose millions because product failures hide in thousands of
> customer complaints. This system reads real complaints, detects emerging
> failure patterns, finds the root cause, and proves it works — it flagged real
> vehicle defects weeks before the official government recalls."*

Every phase in this plan adds one piece of that sentence.

**Inspiration / target employer profile:** [Axion Ray](https://www.axionray.com)
— "Solve your customers' product issues at the speed of AI. From airplanes to
appliances." Their three pillars are exactly this project's three pillars:

| Axion's pillar | This project's module |
|---|---|
| Detect Issues Earlier | Anomaly detection + emerging-issue alerts (Phases 3, 7) |
| Investigate Root Cause | Clustering + severity triage + AI analyst (Phases 4–6, 8) |
| Drive Improvement | Backtest scoreboard proving measured lead time (Phase 7) |

---

## 2. What Changed From v1 (and Why)

| | v1 (archived) | v2 (this plan) |
|---|---|---|
| **Data** | Synthetic generated tickets | **Real NHTSA vehicle complaints + official recalls** |
| **Proof** | "The pipeline runs" | **Backtest: measured lead time vs. real recall dates** |
| **Timeline** | 7 days | ~20 weeks at 2–3 hrs/day (learn + build properly) |
| **Learning** | Assumes ML knowledge | Each phase teaches one concept from baseline upward |
| **Models** | Straight to complex models | **Baseline first, always** (z-score → Isolation Forest, TF-IDF → transformers, logistic regression → XGBoost) |
| **Outcome** | Portfolio piece | A verifiable case study in Axion's exact domain |

**Why synthetic data was the fatal flaw:** 10,000 portfolio projects run
Isolation Forest + DBSCAN + XGBoost on generated data. It proves you can follow
tutorials. Real complaint data — misspelled, angry, rambling, duplicated —
proves you can find signal in noise, which is the actual job.

**The moat:** a public, reproducible backtest table showing your system alerted
on real defects *before* the official recall date. Nobody can fake it, and
almost nobody builds it because it's hard. That's what makes it a moat.

---

## 3. Non-Negotiable Rules

1. **No code you can't explain.** If an AI writes something for you, you
   re-type it, break it, and fix it before it counts as done. Interviewers will
   probe; unexplained code turns the project against you.
2. **Baseline before fancy.** If a 20-line method works, you don't need the
   complex one — and saying so out loud is a senior-engineer signal.
3. **One phase = one concept = one shipped artifact.** Never study without
   building; never build without understanding.
4. **Real data only.** The synthetic data path is deleted, not deprecated.
5. **Honest evaluation.** Report what the system misses, not just what it
   catches. The misses make the wins credible.

---

## 4. System Architecture (Target State)

```mermaid
graph TD
    subgraph Ingestion
        A[NHTSA Complaints API] --> C[DuckDB Warehouse]
        B[NHTSA Recalls API] --> C
    end

    subgraph ML Engine - built phase by phase
        C --> D[Phase 3: Anomaly Detection<br/>z-score baseline + Isolation Forest]
        C --> E[Phase 4: Embeddings<br/>TF-IDF baseline + MiniLM]
        E --> F[Phase 5: Clustering<br/>KMeans baseline + HDBSCAN]
        C --> G[Phase 6: Severity Triage<br/>LogReg baseline + XGBoost]
    end

    subgraph Proof Layer - THE MOAT
        D --> H[Phase 7: Backtest Engine<br/>time-travel replay vs real recalls]
        F --> H
        B --> H
    end

    subgraph Intelligence Layer
        F --> I[Phase 8: Claude RCA Analyst<br/>grounded, cited, cached]
        D --> I
    end

    subgraph Product Layer
        H --> J[Phase 9: FastAPI + Dashboard<br/>alert feed, scoreboard, cluster explorer]
        I --> J
        G --> J
    end

    J --> K[Phase 10: Launch<br/>case study, video, outreach]
```

---

## 5. The Data (The Foundation of Everything)

### Primary sources — free, public, real

| Source | What | How |
|---|---|---|
| **NHTSA Complaints** | Millions of free-text vehicle owner complaints with date, make/model/year, component, crash/fire/injury flags | API: `https://api.nhtsa.gov/complaints/complaintsByVehicle?make=...&model=...&modelYear=...` — or bulk flat files from NHTSA's ODI downloads (better for volume) |
| **NHTSA Recalls** | Official recall records **with dates** — the ground-truth answer key for backtesting | API: `https://api.nhtsa.gov/recalls/recallsByVehicle?make=...&model=...&modelYear=...` |

### Stretch sources (later, for the "airplanes to appliances" story)

| Source | Vertical |
|---|---|
| FAA Service Difficulty Reports | Aviation |
| CPSC Recalls + SaferProducts.gov | Appliances / consumer products |
| FDA MAUDE | Medical devices |

### Vehicle selection (Phase 1, Day 1 task)

Pick **5 vehicles with famous, well-documented 2018–2023 recalls** so the
backtest has known answers to find. Candidates to verify on day 1 (confirm
exact recall IDs and dates from the NHTSA recalls API before committing):

- Chevrolet Bolt (battery fire recalls, 2020–2021) — heavily documented
- Hyundai/Kia models with engine fire campaigns
- A Honda or Toyota model with a major brake or fuel-pump recall
- A Ford model with a known camera/brake recall
- One EV (e.g., a Tesla model) for high complaint volume and contrast

Selection criteria: high complaint volume (>2,000 complaints), at least one
major recall with a clear "complaints existed before recall" window, and
diverse failure types (battery/fire, brakes, engine, electronics).

---

## 6. The 10 Phases — Learn While Building

> Total: ~20 weeks at 2–3 hrs/day. Each phase lists: what you LEARN, what you
> BUILD, the FILES you create, DONE criteria, and the INTERVIEW checkpoint you
> earn. Do them in order. Don't skip.

---

### Phase 0 — Foundations (Weeks 1–2)

- **Learn:** Python fundamentals (functions, classes, dicts, comprehensions),
  pandas (load/filter/groupby/merge), SQL basics via DuckDB, virtualenv, git.
  Resource: Kaggle's free "Python" + "Pandas" micro-courses (~15 hrs total).
- **Build:** Repo reset. Move all prior scaffolded code you don't yet
  understand into `legacy/` (mine it later — don't delete). Create a fresh
  `src/` you fully own. Clean repo hygiene: remove `untitled folder/`, nested
  duplicate dirs, `.DS_Store`; gitignore `.venv/`.
- **Files:** `legacy/` (archived code), fresh `src/__init__.py`, `.gitignore`,
  `README.md` stub.
- **Done when:** You can answer cold: list vs dict and when to use each; total
  sales per month per region in pandas *and* SQL.
- **Interview checkpoint:** none yet — this is the ante.

---

### Phase 1 — Get Real Data: Ingestion (Weeks 3–4)

- **Learn:** Calling APIs with `requests` (pagination, rate limits, retries),
  idempotent ingestion scripts, DuckDB storage, basic data modeling (facts vs
  dimensions).
- **Build:**
  - `src/ingestion/nhtsa_complaints.py` — pull all complaints for the 5 chosen
    vehicles into DuckDB
  - `src/ingestion/nhtsa_recalls.py` — pull matching official recalls (the
    future answer key)
  - **Read 100 raw complaints with your own eyes.** This is mandatory. You'll
    viscerally understand why the product needs to exist.
- **Done when:** One command re-downloads everything from scratch;
  "complaints per month for vehicle X" runs in SQL.
- **Interview checkpoint:** "How did you collect your data? What broke?"
  (Real answer: rate limits, pagination bugs, duplicate records — you'll have
  war stories.)

---

### Phase 2 — Understand the Data: EDA (Week 5)

- **Learn:** Distributions, time series basics, outliers, matplotlib/plotly,
  deduplication, missing-value handling.
- **Build:** One thorough notebook (`notebooks/01_eda.ipynb`): volume over time
  per model, top complained components, text length distribution, duplicates
  found and removed, crash/fire/injury flag rates.
- **Done when:** You can talk for 10 minutes about quirks you personally found
  in the data.
- **Interview checkpoint:** "Walk me through your data" — the opening question
  of every ML interview. You'll have a real answer.

---

### Phase 3 — First ML: Anomaly Detection (Weeks 6–7)

- **Plain-language concept:** "Which days/weeks look weird vs. normal?" A
  component jumping from 5 complaints/week to 40 means something happened in
  the real world (bad part batch, bad software update).
- **Learn (in this order):**
  1. **Baseline:** rolling mean + z-score threshold (~20 lines, fully
     understandable)
  2. **Isolation Forest** (scikit-learn) on multi-feature weekly aggregates
  3. Concepts: unsupervised learning, contamination, why no labels needed
- **Build:** `src/ml/anomaly.py` — per-component weekly spike detector with
  BOTH methods + comparison chart marking detected spikes on the timeline.
- **Done when:** You can explain to a non-engineer what a z-score is, and you
  can articulate one case where Isolation Forest beat the baseline (or
  didn't!).
- **Interview checkpoint:** "I started with a z-score baseline before Isolation
  Forest, because if a simple method works you don't need a complex one."

---

### Phase 4 — Text → Numbers: Embeddings (Weeks 8–9)

- **Plain-language concept:** Embeddings turn a sentence into ~384 numbers that
  act like **GPS coordinates for meaning** — "brakes grind when stopping" and
  "grinding noise during braking" land at nearly the same coordinates despite
  sharing few words.
- **Learn (in this order):**
  1. **TF-IDF** (classic word counting) — and where it fails (synonyms)
  2. **Sentence Transformers** (`all-MiniLM-L6-v2`) — and why it fixes that
  3. Cosine similarity
- **Build:** `src/ml/embeddings.py` + a similarity search demo: paste any
  complaint, get the 10 most similar. Simple and genuinely impressive to
  non-ML people.
- **Done when:** You can explain why TF-IDF thinks "car won't start" and
  "vehicle fails to crank" are unrelated but embeddings know they're the same.
- **Interview checkpoint:** "What is an embedding?" answered with your own
  demo, not a definition.

---

### Phase 5 — Auto-Grouping Issues: Clustering (Weeks 10–11)

- **Plain-language concept:** Let 50,000 complaints organize themselves into
  piles of "same underlying issue" with no labels. Each pile = a potential
  defect investigation.
- **Learn (in this order):**
  1. **KMeans** — simplest; learn its flaw (must guess the number of piles)
  2. **DBSCAN / HDBSCAN** — finds the count itself, allows "noise" points.
     Now the model choice is *defensible*, not copied.
  3. Evaluation: silhouette score + **manually reading and naming clusters**
     (an underrated core skill)
- **Build:** `src/ml/clustering.py` + a cluster report: per cluster — size, top
  terms, 3 example complaints, your hand-written name (e.g., "Rear camera
  failure in cold weather").
- **Done when:** A stranger can read your cluster report and understand the
  defect landscape of a vehicle.
- **Interview checkpoint:** "Why DBSCAN over KMeans?" — you'll have personally
  watched KMeans fail at this task.

---

### Phase 6 — Severity Triage: Classification (Weeks 12–13)

- **Plain-language concept:** NHTSA complaints carry built-in labels — crash,
  fire, injury flags. Train a model to predict from text + metadata whether a
  new complaint is dangerous, so it jumps the review queue.
- **Learn (in this order):**
  1. Train/test split and **data leakage** (the #1 beginner-killer topic)
  2. **Logistic regression baseline** → then **XGBoost**
  3. Metrics with business meaning: *a false negative = a fire report nobody
     read* → optimize recall on the dangerous class, and explain why.
- **Build:** `src/ml/severity.py` + honest evaluation report: confusion
  matrix, precision/recall, error analysis (what it gets wrong and why).
- **Done when:** You can explain precision vs recall using the fire-report
  example without notes.
- **Interview checkpoint:** "Your model is 95% accurate — why might that be
  meaningless?" (class imbalance — you'll have lived it).

---

### Phase 7 — THE MOAT: Backtesting vs Real Recalls (Weeks 14–15)

> **This phase IS the business model. Everything before it is "nice
> pipeline." This is proof.**

- **Plain-language concept:** Pretend it's January 2021. Feed the system only
  data available up to that day. Ask: "any emerging issues?" Advance one week.
  Repeat across 3 years of history. Then check: when your system alerted on a
  component, how many days later did the *real* recall happen?
- **Learn:** Temporal validation, threshold tuning, evaluation methodology —
  the heart of real ML engineering.
- **Build:** `src/backtest/engine.py` — time-travel replay harness producing
  THE table:

  | Real recall | Component | Alert date | Recall date | **Lead time** |
  |---|---|---|---|---|
  | 21V-XXX | Brake hose | 2021-03-02 | 2021-05-14 | **+73 days** |

  Plus three metrics:
  - **Median lead time** (days of early warning across caught recalls)
  - **Precision@10** (of your top-10 alerts, how many became real recalls)
  - **False-alarm rate** (alerts that never became recalls)
  And **the misses** — recalls never caught, with a paragraph each on why.
- **Done when:** The table is reproducible end-to-end with one command.
- **Interview checkpoint:** This is no longer an interview answer; it's a case
  study Axion's own sales team would want.

---

### Phase 8 — The AI Analyst: LLM Layer (Weeks 16–17)

- **Plain-language concept:** ML found the piles and spikes; Claude writes the
  human-readable investigation report — **with citations**.
- **Learn:** Claude API (you already have a key — this is where it gets used),
  prompt design, **grounding** (the model may only cite
  complaint IDs it was actually shown — your anti-hallucination story),
  prompt caching + local result caching, cost-per-report tracking.
- **Build:** `src/ai/analyst.py` — input: cluster + anomaly timeline; output:
  structured RCA report (symptoms, suspected root cause, affected population,
  severity, evidence citations to real complaint IDs). Plus a cost ledger:
  "each report costs $0.0X; caching saves Y%."
- **Done when:** Every claim in a generated report can be clicked through to a
  real complaint.
- **Interview checkpoint:** "How do you stop the LLM from hallucinating?" —
  answered with your grounding + citation design.

---

### Phase 9 — The Product: API + Dashboard + Deploy (Weeks 18–19)

- **Learn:** FastAPI fundamentals, Docker basics, deploying to a host
  (Student Pack: DigitalOcean/Azure credits — or free tiers: HF Spaces /
  Railway / Fly.io), and **basic observability** (what production monitoring
  actually means).
- **Build:**
  - `src/api/` — a few clean endpoints: emerging-issue feed, cluster detail,
    RCA report, backtest scoreboard
  - One polished dashboard page: alert feed, backtest scoreboard, cluster
    explorer, AI report viewer. **One page that looks great beats ten that
    look okay.**
  - **Observability (Student Pack earns its place here):**
    - **Sentry** — error tracking on the FastAPI app (one decorator's worth of
      setup, real production habit)
    - **Datadog** — ship 3–4 custom metrics only: API latency, pipeline run
      duration, Claude cost per report, cache hit rate. One small dashboard.
      This is the "I understand production ML" interview signal — but cap it
      at half a day; monitoring is seasoning, not the meal.
- **Done when:** A live URL anyone can open; `docker compose up` works from a
  fresh clone; an error in the API shows up in Sentry; the Datadog dashboard
  shows real traffic.
- **Interview checkpoint:** "Is it deployed? How do you monitor it?" — yes,
  here's the link, and here's the latency/cost dashboard.

---

### Phase 10 — The Launch: Career Weapon (Week 20)

1. **README leads with results** — the backtest table at the top, architecture
   below it, setup instructions last.
2. **Case study post:** *"I backtested an AI quality-intelligence system
   against real NHTSA recalls. It caught X of Y early (median lead: Z days).
   Here's what it missed and why."* Publish on LinkedIn + a blog.
3. **3-minute demo video** — screen recording, your voice.
4. **Direct outreach** to Axion engineers/founders AND their competitors — not
   job portals. "Hiring paused" pauses pipelines, not exceptions. A candidate
   who shipped a measured mini-Axion on automotive data is an exception.
5. **Interview prep doc** (`docs/interview_prep.md`): for every phase, the 5
   questions an interviewer would ask + your answers.
6. **Custom domain** (Student Pack: free Namecheap `.me` domain) — point it at
   the deployed demo. Small touch, outsized polish for recruiters.
7. *(Optional, high upside)* Open-source the backtest harness as a standalone
   mini-library — the kind of thing that earns stars and recruiter attention.

---

## 6.5 Tooling & Student Pack — Use Only Where It Earns Its Place

> Filter: a tool gets in only if it teaches a real production skill or makes
> the demo stronger. No jabarjasti — resume-padding tools are a time tax.

### Tools that earn their place

| Tool | Source | Phase | Why it's justified |
|---|---|---|---|
| **Claude API** | Your own key | **8** (+ dashboard in 9) | The AI analyst layer — grounded RCA reports, caching, cost ledger. Core to the product. |
| **GitHub Actions** | Free for public repos | 1 onward | CI: run `pytest` on every push. The cheapest "professional engineer" signal there is. |
| **DigitalOcean or Azure credits** | Student Pack | 9 | Real deployment host for the live demo (if free tiers feel limiting). |
| **Sentry** | Student Pack | 9 | Error tracking on the deployed API — minutes to set up, real production habit. |
| **Datadog** | Student Pack | 9 only | 3–4 custom metrics (API latency, pipeline duration, LLM cost/report, cache hit rate) + one dashboard. Genuine MLOps interview signal. **Hard cap: half a day.** |
| **Namecheap domain** | Student Pack | 10 | Custom domain on the demo. Cheap polish. |

### Tools deliberately NOT used (the jabarjasti list)

| Tool | Why skipped |
|---|---|
| MongoDB Atlas | DuckDB already covers storage; adding a second database is complexity theater |
| Heroku | Redundant with DigitalOcean/free tiers |
| Travis/Circle CI | GitHub Actions does it free, simpler |
| GitHub Copilot | **Use with extreme caution before Phase 9.** It directly conflicts with Rule #1 (no code you can't explain). While learning Phases 0–8, write code yourself; Copilot is fine later for boilerplate you already understand. |
| Kubernetes / Terraform credits | Massive learning detour, zero value at this scale |

**The rule of thumb:** every tool must be explainable in one sentence in an
interview — "I used Datadog to track my LLM cost per report and API latency"
is great. "I added MongoDB because the student pack had it" is a red flag.

---

## 7. What Was Cut From v1 (Deliberately)

| Cut | Why |
|---|---|
| Synthetic data generation (v1 Day 1) | The fatal flaw — replaced by real NHTSA data |
| Marketing site (`product-website/` login, pricing pages) | Zero hiring signal, huge time sink |
| Multiple rule-based fallbacks for every model | One working end-to-end path on real data beats a config zoo |
| 7-day timeline | Speed-running creates code you can't defend; the goal is *you* leveling up, not just the artifact |

---

## 8. Target Repo Structure (End State)

```
quality-intelligence-pipeline/
├── README.md                  ← leads with the backtest results table
├── requirements.txt
├── docker-compose.yml
├── data/                      ← DuckDB file + raw cache (gitignored)
├── notebooks/
│   ├── 01_eda.ipynb
│   └── 02_model_experiments.ipynb
├── src/
│   ├── ingestion/             ← Phase 1: nhtsa_complaints.py, nhtsa_recalls.py
│   ├── ml/                    ← Phases 3–6: anomaly.py, embeddings.py,
│   │                            clustering.py, severity.py
│   ├── backtest/              ← Phase 7: engine.py, metrics.py  (THE MOAT)
│   ├── ai/                    ← Phase 8: analyst.py, cache.py, cost_ledger.py
│   └── api/                   ← Phase 9: main.py, routes/
├── dashboard/                 ← Phase 9: one polished page
├── tests/
├── docs/
│   ├── archive_implementation_plan_v1.md
│   ├── case_study.md          ← Phase 10
│   └── interview_prep.md      ← Phase 10
└── legacy/                    ← old scaffolded code, mined for parts
```

---

## 9. Progress Tracker

| Phase | Weeks | Artifact | Status |
|---|---|---|---|
| 0. Foundations | 1–2 | Clean repo + Python/pandas/SQL fluency | ☐ |
| 1. Ingestion | 3–4 | NHTSA complaints + recalls in DuckDB | ☐ |
| 2. EDA | 5 | `01_eda.ipynb` with real findings | ☐ |
| 3. Anomaly detection | 6–7 | z-score + Isolation Forest spike detector | ☐ |
| 4. Embeddings | 8–9 | Similarity search demo | ☐ |
| 5. Clustering | 10–11 | Named cluster report | ☐ |
| 6. Severity triage | 12–13 | Classifier + honest eval report | ☐ |
| 7. **Backtest (MOAT)** | 14–15 | Lead-time table vs real recalls | ☐ |
| 8. AI analyst | 16–17 | Grounded RCA reports + cost ledger | ☐ |
| 9. Product | 18–19 | Live deployed demo | ☐ |
| 10. Launch | 20 | Case study + video + outreach | ☐ |

---

## 10. Definition of Victory

Not "the pipeline runs." Victory is being able to say, with a public link:

> **"My system flagged the emerging [component] failure pattern in [real
> vehicle] N days before NHTSA issued the official recall — here's the
> backtest across all recalls in my dataset, including the ones it missed."**

That sentence gets interviews. The 20 weeks of building it gets you through
them.
