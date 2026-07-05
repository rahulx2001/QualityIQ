# Phase 7 — THE MOAT: Time-Travel Backtesting vs Real Recalls

**Part of Master Plan v2 — Phase 7 (Weeks 14–15)**

> This phase IS the business model. Everything before it is "nice pipeline."
> This is proof.

---

## What you will achieve

- Build a **time-travel backtesting engine** that replays history week by week.
- At each simulated week, the system sees **only** data that existed at that time.
- Record every emerging-issue alert your anomaly detector fires, with its date.
- Match alerts against **real NHTSA recall dates** — the official answer key.
- Produce THE table:

  | Real recall | Component | Alert date | Recall date | **Lead time** |
  |---|---|---|---|---|
  | 21V-XXX | Brake hose | 2021-03-02 | 2021-05-14 | **+73 days** |

- Compute **median lead time**, **precision@10**, and **false-alarm rate**.
- Write an honest **misses section**: recalls the system never caught, and why.
- Make all of it reproducible with **one command**.

You will ship `src/backtest/engine.py` and `src/backtest/metrics.py`.

---

## Why this matters

This is the difference between *"I ran some models"* and *"I measured whether the system works."*

Ten thousand portfolio projects say "I applied Isolation Forest to detect anomalies." Almost none of them answer the only question a business cares about: **did the alerts mean anything?** You will answer it with public, verifiable evidence: real complaints, real recall dates, real lead times. Nobody can fake that table, and almost nobody builds it because it is hard. That is what makes it a moat.

Concretely for your career:

- This table goes at the **top of your README** and the center of your case-study post.
- It is the case study that gets interviews: *"My system flagged the Chevy Bolt battery issue N weeks before the official recall — here is the reproducible backtest."*
- The methodology (temporal validation) is the heart of real ML engineering. Companies lose millions to backtests done wrong. Doing one right, and being able to explain *why* it is right, is a senior signal.
- The honest misses section makes the wins credible. Anyone can cherry-pick hits. Reporting failures with explanations is what separates evidence from marketing.

---

## Concepts explained simply

### Backtesting

Borrowed from finance. Before trusting a trading strategy with real money, you replay history and ask: "if I had followed this strategy in 2020, what would have happened?" We do the same: "if this alert system had been running in 2020, would it have warned about defects before the recalls?"

### Time-travel simulation

Imagine a strict librarian who, when you say "it is March 7, 2021," hands you **only** the complaints received on or before March 7, 2021. Everything later is locked in a vault. Your detector runs on what the librarian hands over — nothing else. Then the clock advances one week and you repeat. For three years of history, that is ~156 simulated weeks.

### Temporal validation — why you can never test on the past using future data

Here is the cardinal sin: testing your "prediction" of a 2021 recall using a model, threshold, or statistic computed from 2022 data. That is like "predicting" yesterday's lottery numbers today. It feels obviously silly stated this way, but it sneaks in quietly:

- Computing a component's *average* weekly complaint count over **the whole dataset**, then flagging 2021 weeks above it. The average contains the future.
- Normalizing or scaling features using full-dataset statistics.
- Letting your anomaly model train on the full timeline, then "scoring" old weeks.

The rule: **everything the system computes at simulated date D must be computable from data received on or before D.** Our engine enforces this with one SQL filter: `WHERE date_received <= D`. Everything downstream of that filter is automatically clean.

### Lead time

The number of days between your alert and the official recall: `lead time = recall_date − alert_date`. Positive lead time = you warned early. +73 days means owners, dealers, and the manufacturer could have known 73 days sooner. Negative lead time means your alert fired *after* the recall — that does not count as a catch.

### Threshold tuning

Your detector has dials: how big a spike (z-score) before alerting, and how many complaints minimum. Set the dials too sensitive and you drown in false alarms; too strict and you miss real defects. Tuning = trying a few settings and picking the best trade-off. **Crucial honesty rule:** tune the dials on one set of recalls (the early years), evaluate on a different set (the later years). If you tune and evaluate on the same recalls, you have quietly memorized the answer key — the temporal-validation sin in a new costume.

### Precision@k (we use precision@10)

Rank all your alerts by strength. Take the top 10. How many of them matched a real recall? If 7 of your 10 strongest alerts pointed to real recalled defects, precision@10 = 0.7. Business meaning: an analyst who only has time to investigate the top of your alert feed — how often is that time well spent?

### False-alarm rate

Of all alert groups your system fired, what fraction never matched any recall? Some "false" alarms are actually real issues that never escalated to a recall — note that nuance in your report — but the metric keeps you honest about noise.

### Why a "misses" section

Some recalls will produce no alert. Maybe complaints only appeared *after* the recall announcement (the publicity effect). Maybe the component label in complaints never matched the recall wording. Maybe volume was just too low to spike. Explaining each miss shows you understand the system's limits — which makes the hits believable.

---

## Step-by-step walkthrough

All commands assume macOS `sh`, run from the project root, with the venv active:

```sh
cd /Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
mkdir -p src/backtest reports
touch src/backtest/__init__.py
```

### Day 1 — Understand the architecture before writing code

The engine is conceptually a single loop. Read this pseudocode until you can redraw it from memory:

```
for each simulated_date in (start .. end, step = 7 days):
    visible = complaints WHERE date_received <= simulated_date   # the librarian
    for each (make, model, component) group in visible:
        build weekly complaint counts up to simulated_date
        compute spike score using ONLY trailing history             # causal
        if score >= threshold and recent volume >= minimum:
            record alert(make, model, component, simulated_date, score)

then, once, after the loop:
    for each real recall:
        find alerts matching (make, model, component-ish) BEFORE recall_date
        if found: lead_time = recall_date - earliest_alert_date     # a CATCH
        else:     it is a MISS
    compute median lead time, precision@10, false-alarm rate
    write THE table + misses to reports/backtest_report.md
```

Two design notes worth understanding:

1. **De-duplicating alerts.** A real emerging issue spikes for many weeks in a row. You do not want 12 separate alerts for one issue. We collapse consecutive alerts for the same (make, model, component) into one **alert episode** keeping the *first* date — because the first date is when the system would have warned you.
2. **"Component-ish" matching.** Complaint components look like `"ELECTRICAL SYSTEM:BATTERY"`; recall components look like `"ELECTRICAL SYSTEM"` or just `"BATTERY"`. Exact string equality would match almost nothing. We match on shared words (token overlap) instead, and we log every match so a human can audit it.

Also check the recalls table schema now, so the code matches reality:

```sh
python -c "import duckdb; con = duckdb.connect('data/nhtsa.duckdb'); print(con.sql('DESCRIBE recalls')); print(con.sql('SELECT * FROM recalls LIMIT 3'))"
```

The code below assumes `recalls` has: `campaign_number`, `make`, `model`, `component`, `recall_date`, `summary`. Adjust names if yours differ.

### Day 2 — Build the weekly counting + causal spike detector

Create `src/backtest/engine.py`:

```python
"""Phase 7: time-travel backtest engine.

Replays history week by week. At each simulated date, the detector sees
ONLY complaints with date_received <= simulated_date. Alerts are recorded
with their dates, then matched against real NHTSA recall dates.

Run with:  python -m src.backtest.engine
"""

import duckdb                              # the complaint warehouse
import pandas as pd                        # dataframes
import numpy as np                         # math helpers
from datetime import timedelta             # date arithmetic

DB_PATH = "data/nhtsa.duckdb"              # built in Phase 1

# --- Detector dials (tuned on EARLY recalls only — see Day 5) ---
Z_THRESHOLD = 3.0      # how many standard deviations above normal = a spike
MIN_WEEKLY = 5         # ignore spikes below this complaint count (too noisy)
BASELINE_WEEKS = 26    # how much trailing history defines "normal" (~6 months)
STEP_DAYS = 7          # advance the simulation one week at a time


def load_weekly_counts() -> pd.DataFrame:
    """Pre-aggregate complaints into weekly counts per (make, model, component).

    Performance trick: instead of re-querying raw complaints 156 times,
    we aggregate ONCE. The time-travel rule is preserved because each row
    is tagged with its week, and the simulation only ever reads rows with
    week <= simulated_date.
    """
    con = duckdb.connect(DB_PATH, read_only=True)        # read-only connection
    df = con.sql("""
        SELECT
            make, model, component,                       -- the issue group key
            date_trunc('week', date_received) AS week,    -- bucket into weeks
            count(*) AS n                                  -- complaints that week
        FROM complaints
        WHERE component IS NOT NULL                       -- need a component to group
        GROUP BY 1, 2, 3, 4
        ORDER BY week
    """).df()
    con.close()
    df["week"] = pd.to_datetime(df["week"])               # ensure datetime type
    return df


def causal_spike_score(counts: np.ndarray) -> float:
    """Z-score of the LAST week vs the trailing baseline before it.

    'Causal' means: the score for week T uses only weeks BEFORE T.
    The baseline (mean, std) never includes the week being scored,
    and never includes the future. This is the no-time-travel guarantee
    inside the detector itself.
    """
    if len(counts) < 9:                       # need at least 8 weeks of history + 1
        return 0.0                            # not enough history to judge "normal"
    history = counts[:-1][-BASELINE_WEEKS:]   # trailing window, EXCLUDING this week
    mean = history.mean()                     # what "normal" volume looks like
    std = history.std()                       # how much normal varies
    if std < 1.0:                             # avoid divide-by-near-zero on quiet
        std = 1.0                             #   components (floor the std)
    return (counts[-1] - mean) / std          # how abnormal is THIS week?
```

Quick sanity check:

```sh
python -c "
from src.backtest.engine import load_weekly_counts
df = load_weekly_counts()
print(df.head())
print(f'{df[\"week\"].min()} -> {df[\"week\"].max()}, {len(df)} group-weeks')
"
```

**Expected output** (shape, not exact values):

```
        make   model            component       week   n
0  CHEVROLET    BOLT  ELECTRICAL SYSTEM  2017-01-02   4
...
2017-01-02 -> 2024-06-10, 18342 group-weeks
```

**Troubleshooting:**
- Empty dataframe → check `component IS NOT NULL`; some NHTSA records use empty strings. Try `WHERE component <> ''` too.
- `date_trunc` error → your `date_received` may be stored as text. Cast it: `date_trunc('week', CAST(date_received AS DATE))`.

### Day 3 — The time-travel loop

Add to `src/backtest/engine.py`:

```python
def run_simulation(weekly: pd.DataFrame) -> pd.DataFrame:
    """Replay history week by week and record every alert fired.

    Returns a dataframe of alert EPISODES: one row per continuous
    spike period per (make, model, component), keeping the FIRST date —
    the date the system would have warned a human.
    """
    start = weekly["week"].min() + timedelta(weeks=10)   # need warm-up history
    end = weekly["week"].max()                           # last week of data
    sim_dates = pd.date_range(start, end, freq=f"{STEP_DAYS}D")   # the clock

    raw_alerts = []                                       # every weekly firing
    for sim_date in sim_dates:                            # === THE TIME MACHINE ===
        # The librarian: only rows at or before the simulated date exist.
        visible = weekly[weekly["week"] <= sim_date]
        # Only groups active in the most recent visible week can spike NOW.
        latest_week = visible["week"].max()               # current week in sim-time
        current = visible[visible["week"] == latest_week] # groups active this week
        for _, row in current.iterrows():                 # check each active group
            if row["n"] < MIN_WEEKLY:                     # too little volume —
                continue                                  #   skip (noise control)
            # Full visible history for this group, oldest -> newest.
            hist = visible[(visible["make"] == row["make"]) &
                           (visible["model"] == row["model"]) &
                           (visible["component"] == row["component"])]
            counts = hist.sort_values("week")["n"].values  # weekly count series
            score = causal_spike_score(counts)             # trailing z-score
            if score >= Z_THRESHOLD:                       # abnormal enough?
                raw_alerts.append({                        # record the firing
                    "make": row["make"],
                    "model": row["model"],
                    "component": row["component"],
                    "alert_date": sim_date,
                    "score": round(float(score), 2),
                    "weekly_count": int(row["n"]),
                })

    alerts = pd.DataFrame(raw_alerts)                      # all weekly firings
    if alerts.empty:                                       # nothing fired at all
        return alerts
    return collapse_episodes(alerts)                       # merge runs into episodes


def collapse_episodes(alerts: pd.DataFrame) -> pd.DataFrame:
    """Merge consecutive weekly firings of the same group into one episode.

    A real emerging issue spikes for many weeks. Twelve alerts for one
    issue is noise; ONE alert with the FIRST firing date is the signal.
    A gap of more than 4 weeks starts a new episode.
    """
    episodes = []                                          # final alert list
    keys = ["make", "model", "component"]                  # group identity
    for _, grp in alerts.sort_values("alert_date").groupby(keys):
        prev_date = None                                   # last firing seen
        current = None                                     # episode being built
        for _, row in grp.iterrows():                      # walk firings in order
            new_episode = (prev_date is None or            # first firing ever, or
                           (row["alert_date"] - prev_date).days > 28)  # long gap
            if new_episode:
                if current is not None:                    # close previous episode
                    episodes.append(current)
                current = row.to_dict()                    # open a new episode
            else:                                          # same episode continues:
                current["score"] = max(current["score"], row["score"])  # keep peak
            prev_date = row["alert_date"]                  # advance the cursor
        episodes.append(current)                           # close the last episode
    out = pd.DataFrame(episodes)
    print(f"{len(alerts)} weekly firings -> {len(out)} alert episodes")
    return out
```

> **Patience note:** the loop re-filters the dataframe for every group, every week. With 5 vehicles it should finish in a few minutes. If it is too slow, the standard fix is to pre-pivot each group's series once and walk an index instead — but make it correct first, fast second.

### Day 4 — Match alerts to real recalls and compute lead time

Create `src/backtest/metrics.py`:

```python
"""Phase 7: match alert episodes to real recalls; compute the scoreboard."""

import duckdb                              # to load the recalls answer key
import pandas as pd                        # dataframes

DB_PATH = "data/nhtsa.duckdb"

# An alert "predicts" a recall only if it fires BEFORE the recall date,
# and not absurdly early. 540 days ≈ 18 months: a defect wave can take
# that long to become an official recall.
MAX_LEAD_DAYS = 540

# Generic words that would create fake component matches.
STOPWORDS = {"system", "and", "or", "of", "the", "assembly", "unknown"}


def load_recalls() -> pd.DataFrame:
    """Load the official recalls — the ground-truth answer key."""
    con = duckdb.connect(DB_PATH, read_only=True)
    df = con.sql("""
        SELECT campaign_number, make, model, component,
               recall_date, summary
        FROM recalls
        ORDER BY recall_date
    """).df()
    con.close()
    df["recall_date"] = pd.to_datetime(df["recall_date"])   # ensure datetime
    return df


def component_tokens(text: str) -> set:
    """Turn a component string into meaningful comparison words.

    'ELECTRICAL SYSTEM:BATTERY' -> {'electrical', 'battery'}
    """
    words = str(text).lower().replace(":", " ").replace(",", " ").split()
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def components_match(a: str, b: str) -> bool:
    """Component-ish matching: do the two strings share any meaningful word?

    Exact equality matches almost nothing ('ELECTRICAL SYSTEM:BATTERY'
    vs 'ELECTRICAL SYSTEM'), so we use token overlap. Every match is
    written to the report so a human can audit it.
    """
    return len(component_tokens(a) & component_tokens(b)) > 0


def match_alerts_to_recalls(alerts: pd.DataFrame, recalls: pd.DataFrame):
    """The judgment step: which recalls did we catch, and how early?

    For each recall, find alert episodes for the same make+model with a
    component-ish match, firing within MAX_LEAD_DAYS BEFORE recall_date.
    The EARLIEST such alert defines the lead time.
    """
    catches, misses = [], []                               # the two outcomes
    matched_alert_idx = set()                              # alerts that hit a recall
    for _, rec in recalls.iterrows():                      # walk the answer key
        cand = alerts[                                     # candidate alerts:
            (alerts["make"].str.upper() == str(rec["make"]).upper()) &
            (alerts["model"].str.upper() == str(rec["model"]).upper()) &
            (alerts["alert_date"] < rec["recall_date"]) &  # STRICTLY before recall
            (alerts["alert_date"] >=                       # not absurdly early
             rec["recall_date"] - pd.Timedelta(days=MAX_LEAD_DAYS))
        ]
        # Keep only component-ish matches.
        cand = cand[cand["component"].apply(
            lambda c: components_match(c, rec["component"]))]
        if len(cand) == 0:                                 # nothing fired in time
            misses.append(rec.to_dict())                   # an honest MISS
            continue
        first = cand.sort_values("alert_date").iloc[0]     # earliest warning
        matched_alert_idx.update(cand.index)               # mark alerts as useful
        catches.append({
            "campaign": rec["campaign_number"],
            "recall_component": rec["component"],
            "alert_component": first["component"],          # auditable match
            "make": rec["make"], "model": rec["model"],
            "alert_date": first["alert_date"].date(),
            "recall_date": rec["recall_date"].date(),
            "lead_days": (rec["recall_date"] - first["alert_date"]).days,
            "score": first["score"],
        })
    return pd.DataFrame(catches), pd.DataFrame(misses), matched_alert_idx


def scoreboard(catches: pd.DataFrame, alerts: pd.DataFrame,
               matched_idx: set) -> dict:
    """The three headline metrics."""
    # Median lead time: the typical early-warning window across catches.
    median_lead = float(catches["lead_days"].median()) if len(catches) else 0.0
    # Precision@10: of the 10 STRONGEST alerts, how many matched a recall?
    top10 = alerts.sort_values("score", ascending=False).head(10)
    p_at_10 = sum(i in matched_idx for i in top10.index) / max(len(top10), 1)
    # False-alarm rate: alert episodes that never matched any recall.
    fa_rate = 1 - (len(matched_idx & set(alerts.index)) / max(len(alerts), 1))
    return {"median_lead_days": median_lead,
            "precision_at_10": round(p_at_10, 2),
            "false_alarm_rate": round(fa_rate, 2)}
```

### Day 5 — Honest threshold tuning (avoid the second sin)

Here is the trap: you run the backtest, see disappointing results, nudge `Z_THRESHOLD` until the table looks good, and publish. You just **tuned on your test set**. Your numbers are now memorized, not predicted.

The honest protocol — add this discipline, not necessarily more code:

1. Split your recalls **by date**: recalls before some cutoff (e.g., 2021-01-01) are the **tuning set**; recalls after it are the **evaluation set**.
2. Try a small grid of dials (e.g., `Z_THRESHOLD` ∈ {2.5, 3.0, 3.5}, `MIN_WEEKLY` ∈ {3, 5, 8}) and pick the combination with the best catch-rate/false-alarm trade-off **on the tuning recalls only**.
3. Freeze the dials. Run once on the evaluation recalls. **Those numbers are your headline.** Report both sets separately in the report.

Write the cutoff and chosen dials in your report. One honest sentence — *"thresholds were tuned on pre-2021 recalls and evaluated on post-2021 recalls"* — is worth more in an interview than any single metric.

### Day 6 — The report generator and the one command

Add the orchestration to the bottom of `src/backtest/engine.py`:

```python
def write_report(catches, misses, alerts, stats,
                 path="reports/backtest_report.md"):
    """Write THE table + metrics + honest misses to a markdown report."""
    lines = ["# Backtest Scoreboard — Alerts vs Real NHTSA Recalls\n"]
    lines.append(f"- **Median lead time:** {stats['median_lead_days']:.0f} days")
    lines.append(f"- **Precision@10:** {stats['precision_at_10']}")
    lines.append(f"- **False-alarm rate:** {stats['false_alarm_rate']}")
    lines.append(f"- Alert episodes: {len(alerts)} | "
                 f"Recalls caught: {len(catches)} | Missed: {len(misses)}\n")

    lines.append("## Catches\n")                           # THE table
    lines.append("| Real recall | Component | Alert date | "
                 "Recall date | Lead time |")
    lines.append("|---|---|---|---|---|")
    for _, c in catches.sort_values("lead_days",
                                    ascending=False).iterrows():
        lines.append(f"| {c['campaign']} | {c['recall_component']} | "
                     f"{c['alert_date']} | {c['recall_date']} | "
                     f"**+{c['lead_days']} days** |")

    lines.append("\n## Misses (the honest section)\n")     # credibility section
    lines.append("Recalls with no qualifying alert. Investigate each and "
                 "replace the placeholder with YOUR explanation:\n")
    for _, m in misses.iterrows():
        lines.append(f"- **{m['campaign_number']}** ({m['make']} {m['model']}, "
                     f"{m['component']}, {pd.to_datetime(m['recall_date']).date()})"
                     f" — WHY MISSED: <fill in: low volume? complaints only "
                     f"after announcement? component label mismatch?>")

    with open(path, "w") as f:                             # write to disk
        f.write("\n".join(lines))
    print(f"Report written to {path}")


if __name__ == "__main__":
    # ONE COMMAND reproduces everything: python -m src.backtest.engine
    from src.backtest.metrics import (load_recalls, match_alerts_to_recalls,
                                      scoreboard)
    weekly = load_weekly_counts()                          # aggregate once
    alerts = run_simulation(weekly)                        # time-travel replay
    recalls = load_recalls()                               # the answer key
    catches, misses, matched = match_alerts_to_recalls(alerts, recalls)
    stats = scoreboard(catches, alerts, matched)           # headline metrics
    print(stats)                                           # show in terminal too
    write_report(catches, misses, alerts, stats)           # THE artifact
```

Run the one command:

```sh
python -m src.backtest.engine
```

**Expected output** (your numbers will differ — these are illustrative):

```
1843 weekly firings -> 67 alert episodes
{'median_lead_days': 58.0, 'precision_at_10': 0.6, 'false_alarm_rate': 0.72}
Report written to reports/backtest_report.md
```

Open `reports/backtest_report.md` in Zed. Now do the human part: investigate every miss and replace each placeholder with a real explanation. Query the data for each missed recall:

```sh
python -c "
import duckdb
con = duckdb.connect('data/nhtsa.duckdb', read_only=True)
print(con.sql(\"\"\"
    SELECT date_trunc('month', date_received) AS month, count(*) AS n
    FROM complaints
    WHERE model = 'BOLT' AND component LIKE '%BATTERY%'
    GROUP BY 1 ORDER BY 1
\"\"\"))
"
```

If complaints only surged *after* the recall date, that miss explains itself: the publicity effect — people complain once the news tells them their car is affected. Write that down. It is one of the most interesting findings in the whole project.

**Troubleshooting:**
- **Zero catches.** Print a few alerts and a few recalls side by side. Usually it is matching: make/model casing (`"Chevrolet"` vs `"CHEVROLET"`) or component wording. Loosen `components_match`, check the audit columns.
- **Hundreds of episodes, terrible false-alarm rate.** Raise `Z_THRESHOLD` or `MIN_WEEKLY` — but only via the Day 5 protocol.
- **Simulation too slow.** Reduce date range first to verify correctness on one year, then optimize.
- **Negative lead times appearing.** Impossible if the `alert_date < recall_date` filter is in place — if you see one, you have a date-type bug (string vs datetime comparison).

### Day 7 — Sanity checks that prove there is no time travel

Two cheap tests that make your claim bulletproof:

1. **The truncation test.** Delete (in a copy) all complaints after 2021-06-01, rerun, and confirm every alert dated before 2021-06-01 is **identical** to the full run. If a later complaint changes an earlier alert, you have leakage.
2. **The shuffle test.** Randomly shuffle `date_received` (in a copy) and rerun. Lead times should collapse to noise. If your scoreboard still looks great on shuffled dates, your metrics are measuring something other than early warning.

Mention both tests in your report. *"I verified causality with a truncation test"* is a sentence very few candidates can say.

---

## Self-test checkpoint

1. What is temporal validation, and what is the one SQL condition that enforces it in our engine?
2. Why does `causal_spike_score` exclude the current week from the baseline window?
3. Define lead time. What does a negative lead time mean, and how do we treat it?
4. Why do we collapse weekly firings into episodes keeping the *first* date?
5. Why must thresholds be tuned on different recalls than the ones we evaluate on?
6. What does precision@10 mean to an analyst using the alert feed?
7. Why is exact string matching on components a bad idea here?
8. Why does the report include misses — isn't that bad marketing?

*Answers at the end of this file.*

## Common beginner mistakes

1. **Using future data in the past.** Computing means, scalers, vocabularies, or model fits over the full dataset and then "detecting" old anomalies with them. The fix is structural: one `date_received <= simulated_date` filter, and the truncation test to prove it.
2. **Tuning thresholds on the same recalls you evaluate on.** Nudging dials until the table looks good = memorizing the answer key. Tune on pre-cutoff recalls, evaluate frozen dials on post-cutoff recalls, report both.
3. **Counting an alert that fires after the recall as a catch.** Post-recall complaint surges are publicity, not prediction. Enforce `alert_date < recall_date` strictly.
4. **One alert per week instead of per episode.** Twelve firings for one defect inflates your alert count and wrecks the false-alarm calculation. Collapse runs; keep the first date.
5. **Silent fuzzy matching.** Token overlap can incorrectly join "ELECTRICAL SYSTEM" alerts to an unrelated electrical recall. Always write both component strings into the table so every match is auditable by a human.
6. **Polishing the table by hand.** If the table cannot be regenerated by one command from raw data, it is not evidence — it is a screenshot. Resist all manual edits to the catches table.

## Definition of done

- [ ] `python -m src.backtest.engine` reproduces THE table end-to-end **with one command**.
- [ ] Every number in the report is generated, not hand-edited.
- [ ] The detector is causal: baseline statistics use only trailing history; the truncation test passes.
- [ ] Thresholds tuned on early recalls, evaluated on later recalls; the cutoff is documented in the report.
- [ ] THE table exists: | Real recall | Component | Alert date | Recall date | Lead time |.
- [ ] Median lead time, precision@10, and false-alarm rate are reported.
- [ ] The misses section lists every uncaught recall with a written explanation each.
- [ ] Component matches are auditable (both strings shown side by side).

## Interview checkpoint

**Q: "How do you know your system actually works?"**
A: *"I backtested it against real NHTSA recalls. The engine replays three years of history week by week; at each simulated date it only sees complaints received by that date — enforced by a single date filter and verified with a truncation test. It records when emerging-issue alerts fire, then matches them to official recall dates. The result is a reproducible table: median lead time of N days across the recalls it caught, precision@10 of X, plus a documented misses section. One command regenerates everything from raw data."*

**Q: "How did you avoid fooling yourself with the thresholds?"**
A: *"I split the recalls by date: thresholds were tuned only on pre-2021 recalls, then frozen and evaluated on post-2021 recalls. Tuning and evaluating on the same recalls would mean memorizing the answer key, so I report the two sets separately."*

**Q: "What did the system miss, and why?"**
A: *"[Your real answer from the report.] For example, one recall produced almost no complaints until the recall was announced — the spike came from publicity, not the defect — so no early-warning system based on complaint volume could have caught it. Knowing which failures are detectable from this signal and which are not is the most useful thing the backtest taught me."*

## What's next

Phase 8 — the AI analyst: Claude reads each flagged cluster and writes a grounded, cited root-cause report. Open `phase8_ai_analyst.md`.

---

## Self-test answers

1. Temporal validation means evaluating the system only on information that was available at the simulated decision time. In our engine it is enforced by `WHERE date_received <= simulated_date` (the pandas equivalent: `weekly["week"] <= sim_date`) — everything downstream of that filter is automatically clean.
2. Because the week being scored must be judged against what was "normal" *before* it. If the current week is inside the baseline, a huge spike inflates its own mean and std, hiding itself — and the baseline would also no longer be strictly trailing.
3. Lead time = recall_date − alert_date. Negative means the alert fired after the recall was already announced — it predicted nothing, so it does not count as a catch (we filter to `alert_date < recall_date`).
4. Because one defect produces many consecutive spike weeks. One episode = one issue, and the *first* date is when the system would actually have warned a human — using a later date would understate (or fabricate) lead time.
5. If you adjust the dials until the evaluation recalls look good, the numbers describe your tuning effort, not the system's predictive power. Out-of-sample recalls keep the headline numbers honest.
6. "If you only have time to investigate our 10 strongest alerts, this fraction of them will turn out to be real recalled defects." It measures whether the top of the feed is worth an analyst's time.
7. Complaint and recall component taxonomies use different wording ("ELECTRICAL SYSTEM:BATTERY" vs "ELECTRICAL SYSTEM"), so exact equality matches almost nothing and the catch rate collapses falsely. Token overlap with auditable logging is the practical compromise.
8. The opposite — the misses make the hits credible. A report with only wins looks cherry-picked. Explained failures show you understand the system's limits, which is precisely what a serious employer is checking for.
