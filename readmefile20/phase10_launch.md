# Phase 10 — The Launch: Turning the Project Into a Career Weapon

> Part of **Master Plan v2 — Phase 10 (Week 20)**

---

## What you will achieve

In one week you will turn 19 weeks of building into:

1. A **README that leads with results** — the backtest table first.
2. A published **case study post** (LinkedIn + a blog).
3. A **3-minute demo video** with your voice.
4. **Direct outreach** to Axion Ray engineers/founders and their competitors.
5. An **interview prep doc** covering every phase (`docs/interview_prep.md`).
6. A **custom domain** (free Namecheap `.me` from the Student Pack) on the demo.
7. *(Optional)* The backtest harness open-sourced as a mini-library.

This week produces no new code. It produces *reach*. A great project nobody
sees has the same career value as no project.

---

## Why this matters

You built something almost nobody builds: a measured, honest backtest
against real government recall data. But hiring managers do not read code
first. They read a headline, then a table, then maybe — *maybe* — the code.

Phase 10 is about controlling that first 30 seconds. And one honest truth:
**"hiring paused" pauses pipelines, not exceptions.** Companies that froze
their job portal still talk to a candidate who shipped a measured
mini-version of their own product on their own domain's data. Your job this
week is to become that exception and make sure the right people see it.

---

## Concepts explained simply

**What is a case study (vs a project description)?**
A project description says what you built. A case study says what you
*proved*, with numbers, including what failed. "I built an ML pipeline" is a
description. "It caught 4 of 6 recalls early, median lead 51 days, and here
are the 2 it missed and why" is a case study. Case studies get read.

**What is "leading with results"?**
Put the most impressive verified fact in the first three lines of
everything: README, post, video, cold message. People decide in seconds
whether to keep reading. Architecture diagrams do not stop scrolling;
"flagged a real defect 73 days before the official recall" does.

**What is direct outreach?**
Skipping the job portal and messaging a specific human — an engineer or
founder — with something specifically valuable to them. Job portals are a
queue of thousands of identical resumes. A short message with a real result
in their exact domain is a different category of contact.

**Why honesty about misses?**
Anyone can claim wins. Reporting misses with explanations is what makes the
wins believable — it signals you evaluated like an engineer, not a marketer.
This is Rule #5 of the master plan, applied to marketing.

---

## Step-by-step walkthrough

### Day 1 — Rewrite the README (results first)

Order: **results → demo → architecture → setup**. Most READMEs do the
opposite and lose the reader before the good part.

Template skeleton for `README.md` — fill in your real numbers:

```markdown
# AI Product Quality Intelligence Platform

> **This system flagged real vehicle defects a median of [Z] days before
> NHTSA issued the official recalls — backtested against [Y] real recalls
> from 2018–2023.**

🔗 **Live demo:** https://yourdomain.me · 🎬 **3-min video:** [link]

## Backtest results (the headline)

| Real recall | Component | Alert date | Recall date | Lead time |
|---|---|---|---|---|
| 21V-XXX | Brake hose | 2021-03-02 | 2021-05-14 | **+73 days** |
| ...your real rows... | | | | |

- **Median lead time:** [Z] days · **Precision@10:** [P] · **Caught:** [X]/[Y]
- **The misses:** [N] recalls were not caught.
  [One honest sentence each — e.g. "too few complaints before the recall
  for any volume-based signal."]
- Reproduce it: `python -m src.backtest.engine`

## What it does

Reads real NHTSA complaints → detects emerging failure spikes → clusters
complaints into defect groups → triages severity → generates grounded,
cited AI root-cause reports → and proves itself by time-travel backtesting
against official recall dates.

## How it works

[Architecture diagram from the master plan]

[One short paragraph per layer: ingestion, ML engine, backtest, AI analyst,
product. One sentence on each baseline-vs-fancy choice.]

## Tech & cost

Python · DuckDB · scikit-learn · sentence-transformers · HDBSCAN · XGBoost
· Claude API ($0.0X per RCA report, [Y]% cache savings) · FastAPI · Docker
· Sentry · Datadog

## Run it yourself

git clone ... && docker compose up
```

Read it on your phone. If the backtest table is not visible almost
immediately, tighten it.

### Day 2 — Write the case study post

Title: *"I backtested an AI quality-intelligence system against real NHTSA
recalls. It caught X of Y early (median lead: Z days). Here's what it
missed and why."*

Outline (~800–1,200 words):

1. **Hook (2–3 lines).** The headline number. "In March 2021, my system
   flagged a spike in brake complaints for [vehicle]. The official recall
   came 73 days later."
2. **Problem (1 short paragraph).** Defects hide in thousands of messy,
   angry, misspelled complaints. Companies find them late; recalls and
   lawsuits follow.
3. **Approach (1 paragraph + diagram).** Plain words: detect weird weeks,
   group similar complaints, triage danger, let an LLM write the cited
   investigation report. One line on baseline-first: "I started every model
   with the simplest method that could work."
4. **Results table.** The backtest table, with one line explaining how
   time-travel replay works ("the system only ever sees data available
   before each simulated date").
5. **The honest misses.** Each missed recall + why. This section makes
   readers trust everything above it. Do not skip it.
6. **Lessons learned (3–5 bullets).** Real ones: pagination bugs, KMeans
   failing, leakage scare, grounding the LLM with citations.
7. **Links.** Live demo, video, repo. One line: "I'm looking for ML/AI
   engineering roles in product quality intelligence — happy to talk."

Publishing:

- **A blog first** (dev.to or Medium are zero-setup; a personal site is
  better long-term). This is the canonical URL you link everywhere.
- **LinkedIn second**: a shortened version (hook + table screenshot +
  3 bullets + link to the full post). Native LinkedIn text travels further
  than bare links.
- Also save it as `docs/case_study.md` in the repo.

### Day 3 — Record the 3-minute demo video

Script outline (write it out, read it twice before recording):

- **0:00–0:30 — Problem.** "Manufacturers lose millions because defects
  hide in complaint data. I built a system that finds them early — and
  proved it against real government recalls."
- **0:30–1:30 — Live demo.** Walk the four dashboard views in order:
  alert feed → click a cluster in the explorer → open its AI report (point
  at one citation: "every claim links to a real complaint ID") → land on
  the backtest scoreboard.
- **1:30–2:30 — Results.** Stay on the scoreboard. Walk one green row
  ("alerted here, recall came 73 days later") and one red miss ("this one
  it missed — too few complaints before the recall"). Honesty on camera is
  rare and memorable.
- **2:30–3:00 — Architecture + close.** Show the diagram for 15 seconds,
  then: "Built in 20 weeks, deployed and monitored. Link in the
  description."

Recording on macOS (built-in, free):

1. Press `Cmd+Shift+5` → choose "Record Selected Portion" → select your
   browser window → Options → pick your microphone.
2. Record in one take if possible; small stumbles are fine and human.
   Re-record at most twice — done beats perfect.
3. Stop with the menu-bar icon. The file saves to your Desktop as `.mov`.
4. Upload to YouTube as **Unlisted**. Link it from the README, the case
   study, and your LinkedIn post.

Practical tips: close other tabs and notifications (`Cmd+Shift+5` won't
hide them for you — turn on Do Not Disturb), zoom the browser to ~125% so
text is readable, and speak slightly slower than feels natural.

### Day 4 — Direct outreach

**Who to find:**

- **Axion Ray:** LinkedIn → company page → "People" tab. Target ML
  engineers, founding engineers, founders, and recruiters — in that order
  of message-fit. Also check their site's team/blog pages for names.
- **Competitors / adjacent companies:** search LinkedIn and Google for
  "product quality intelligence AI", "warranty analytics AI", "field
  failure detection ML". Aim for a list of **15–20 people across 5–8
  companies**.

**The cold message** (short — under 100 words; people read these on phones):

```
Hi [Name],

I spent the last 5 months building a mini version of what [Company] does,
using public NHTSA data: complaint ingestion → anomaly detection →
clustering → LLM root-cause reports — with a backtest against real
recalls. It caught [X] of [Y] early, median lead time [Z] days.

Case study with the full results table (including the misses):
[link]  ·  Live demo: [link]

I'd love 15 minutes of your feedback on the approach — and I'm exploring
ML engineering roles. Either way, thanks for the inspiration.

[Your name]
```

Why this works: it leads with *their* domain and a measured number, asks
for feedback (easy yes) rather than a job (hard yes), and proves seriousness
with links.

**Etiquette:**

- Personalize the first line per person (their talk, blog post, or product
  feature). One sentence is enough.
- **One** follow-up after 7–10 days: "Just floating this back up — the
  short version is [headline number] + [link]. No worries if it's not the
  right time." Then stop. Never send a third.
- Track everything in a simple `docs/outreach_tracker.md` table:
  name · company · date sent · follow-up date · reply.
- Send 3–5 per day, not 20 at once — you'll improve the message as you
  learn what gets replies.

### Day 5 — Interview prep doc

Create `docs/interview_prep.md`. For **every phase 0–9**: the 5 questions an
interviewer would most likely ask, plus your answer **drafted from your own
experience** — your real numbers, your real bugs, your real choices. Write
answers in your own words; that is the whole point.

Structure:

```markdown
# Interview Prep — Question Bank by Phase

## Phase 1 — Ingestion
1. How did you collect your data? What broke?
   → My answer: [pagination bug story, rate limits, duplicates...]
2. How did you make ingestion idempotent?
3. Why DuckDB and not Postgres/MongoDB?
4. How did you handle duplicate complaints?
5. How would this scale to 100x the data?

## Phase 3 — Anomaly detection
1. Explain a z-score to a non-engineer.
2. Why start with a baseline before Isolation Forest?
...
```

Seed questions for the other phases (write 5 per phase, answers from your
own work):

- **Phase 0:** list vs dict; groupby in pandas and in SQL.
- **Phase 2:** "Walk me through your data." Quirks you found. How you
  handled duplicates and missing values.
- **Phase 4:** What is an embedding? Where does TF-IDF fail? What is cosine
  similarity?
- **Phase 5:** Why HDBSCAN over KMeans? How did you evaluate clusters
  without labels?
- **Phase 6:** What is data leakage? Why optimize recall on the dangerous
  class? Why might 95% accuracy be meaningless?
- **Phase 7:** How does the backtest avoid look-ahead bias? How did you tune
  thresholds? What did it miss and why?
- **Phase 8:** How do you stop the LLM hallucinating? What does a report
  cost? How does caching work?
- **Phase 9:** Is it deployed? How do you monitor it? Why this stack?

Then rehearse out loud — answers that exist only on paper evaporate under
pressure. Test yourself on three random questions per day this week.

### Day 6 — Custom domain

1. GitHub Student Pack → Namecheap offer → claim your free `.me` domain
   (e.g. `yourname.me` or `qualityintel.me`).
2. Point it at the deployed app:
   - **DigitalOcean App Platform:** App → Settings → Domains → Add Domain →
     it shows you the CNAME record to create.
   - In Namecheap: Domain List → Manage → Advanced DNS → Add a **CNAME**
     record, Host `@` (or `www`), Value = the address your host gave you.
3. Wait for DNS (minutes to a few hours). Check from your terminal:

```sh
# Shows what your domain currently resolves to
dig +short yourdomain.me
```

4. Confirm `https://` works (App Platform issues the certificate
   automatically). Then update **every link** — README, case study,
   LinkedIn, video description — to use the custom domain.

### Day 7 (optional) — Open-source the backtest harness

The backtest engine is the most original thing you built. As a standalone
mini-library it can earn stars and recruiter attention:

1. New repo, e.g. `recall-backtest`.
2. Extract `src/backtest/engine.py` + `metrics.py`, generalized: input = a
   table of alerts (entity, date) + a table of ground-truth events (entity,
   date); output = the lead-time table + median lead + precision@k +
   false-alarm rate.
3. README with one runnable example using a small included sample dataset.
4. MIT license, 3–4 pytest tests, `pip install -e .` instructions.
5. Link it from the case study: "the backtest harness is open source."

Skip this if energy is low — outreach (Day 4) has higher expected value.
Come back to it later.

---

## Self-test checkpoint

1. What goes at the very top of the README, and why?
2. What is the difference between a project description and a case study?
3. Why does the case study include the recalls the system missed?
4. What are the four parts of the 3-minute video, with rough timings?
5. Why does the cold message ask for feedback instead of a job?
6. How many follow-ups do you send to someone who doesn't reply?
7. Why write `docs/interview_prep.md` yourself instead of generating it?

---

## Common beginner mistakes

1. **Architecture-first README.** Diagrams before results means most
   readers never reach the results. Table first, always.
2. **Perfectionism on the video.** Take three is your ceiling. A slightly
   imperfect human video ships; a perfect one never does.
3. **Mass generic outreach.** 100 copy-pasted messages get 0 replies.
   15 personalized ones get conversations.
4. **Hiding the misses.** A 100%-win story reads as fake and dies in the
   first technical interview. Honest misses are your credibility.
5. **Burying the lead-time number.** "[Z] days before the official recall"
   must appear in the README headline, the post hook, the video open, and
   the cold message. It is the whole moat — repeat it.
6. **Stopping after one week.** Outreach is a campaign. Keep sending 3–5
   messages a week and engage with replies; week 20 starts it, it doesn't
   end it.

---

## Definition of done

- [ ] README opens with the backtest table and headline numbers
- [ ] Case study published on a blog AND posted to LinkedIn
- [ ] `docs/case_study.md` committed to the repo
- [ ] 3-minute video uploaded (unlisted) and linked everywhere
- [ ] 15–20 outreach targets listed; first batch of messages sent
- [ ] `docs/outreach_tracker.md` exists and is being updated
- [ ] `docs/interview_prep.md` has 5 Q&As for every phase 0–9
- [ ] Custom `.me` domain serves the live demo over HTTPS
- [ ] You rehearsed your 60-second project pitch out loud, from memory

---

## Interview checkpoint

**Q: "Tell me about this project."** (the 60-second pitch)

> "I built an AI quality-intelligence platform on real NHTSA vehicle
> complaint data — the same problem Axion Ray solves commercially. It
> ingests complaints, detects emerging failure spikes, clusters them into
> defect groups, and uses Claude to write root-cause reports where every
> claim cites a real complaint ID. The key part is the backtest: I replayed
> three years of history week by week, with the system only ever seeing
> data available at each simulated date, and compared its alerts to real
> recall dates. It caught X of Y recalls early with a median lead time of
> Z days — and I document the misses too. It's deployed at [domain], in
> Docker, monitored with Sentry and Datadog."

**Q: "What would you do differently?"**

> Pick 2–3 real ones from your `interview_prep.md` — e.g. "I'd pick the
> vehicle set more carefully up front; one of mine had too few pre-recall
> complaints for any volume-based method to catch." Specific, honest,
> shows growth.

---

## Self-test answers

1. The backtest results table and headline numbers — readers decide in
   seconds whether to keep reading, and results are what stop the scroll.
2. A description says what you built; a case study proves what happened,
   with numbers, including failures.
3. Honest misses make the wins believable and signal real engineering
   evaluation — and they survive technical scrutiny in interviews.
4. ~30s problem, ~60s live demo of the four views, ~60s backtest results
   (one win + one miss), ~30s architecture + close.
5. Feedback is an easy yes that starts a conversation; a job ask is an
   easy no. Conversations lead to referrals and interviews.
6. Exactly one, after 7–10 days. Then stop.
7. Generated answers evaporate under interview pressure. Answers built from
   your own bugs and decisions are the only ones you can defend — Rule #1.

---

## What's next

Nothing in the plan — you finished Master Plan v2. What's next is the
campaign: keep outreach going weekly, answer replies fast, iterate the case
study based on questions you get, and walk into interviews with a public,
reproducible proof that almost no other candidate has. The 20 weeks of
building it is what gets you through them.
