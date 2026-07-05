# Phase 3 Tutorial — Your First ML: Anomaly Detection

**Part of Master Plan v2 — Phase 3 (Weeks 6–7)**

---

## What you will achieve

By the end of this guide you will:

- Understand what an "anomaly" is, in plain words.
- Build a **z-score spike detector** in about 20 lines of code, and understand every line.
- Build an **Isolation Forest** detector using scikit-learn.
- Compare both methods on the same real NHTSA data and say which one worked better, and where.
- Ship the file `src/ml/anomaly.py` — a per-component weekly spike detector with BOTH methods.
- Produce a matplotlib chart that marks detected spikes on a timeline.

This is your first real machine learning code. It runs on real complaints from real car owners.

---

## Why this matters

Remember the business story: *manufacturers lose millions because product failures hide in thousands of complaints.*

A failure pattern almost never announces itself. It looks like this: a component normally gets 5 complaints per week. Then one week it gets 12. Then 25. Then 40. Something happened in the real world — a bad batch of parts, a broken software update. The company that notices at week 1 saves millions. The company that notices at month 6 issues a recall.

Your job in this phase: **teach a computer to notice the jump.**

This phase also feeds Phase 7 (the backtest). The spike detector you build here is the thing we will later "time-travel" through history, to prove it would have flagged real defects before the official recalls.

**Interview value:** Anomaly detection is one of the most common applied-ML interview topics. And the way you will learn it — *baseline first, fancy second* — is itself a senior-engineer signal. You will be able to say: "I started with a 20-line z-score baseline. Only then did I try Isolation Forest, and I can tell you exactly where each one won."

---

## Concepts explained simply

Read this section slowly. Every later step uses these words.

### What is an anomaly?

An anomaly is a data point that does not fit the normal pattern. If your electricity bill is usually around 1,000 rupees and one month it is 9,000, that month is an anomaly. It does not tell you *why* — maybe a broken meter, maybe a new AC. It tells you *where to look*.

In our project: a week where one component (like "BRAKES") gets far more complaints than usual.

### What is a mean (average)?

Add all the numbers, divide by how many there are. If the last 8 weeks had complaint counts `[5, 6, 4, 5, 7, 5, 6, 5]`, the mean is 43 / 8 = 5.4. The mean is "the normal level".

### What is standard deviation?

Standard deviation measures **how spread out** the numbers are around the mean.

Analogy: two students both average 60 marks. Student A scores 58, 61, 59, 62 — very steady. Student B scores 30, 90, 40, 80 — wild swings. Same mean, very different spread. Student A has a *small* standard deviation. Student B has a *large* one.

Why we need it: a jump from 5 to 15 complaints is shocking if the counts are usually steady, but boring if the counts always swing between 0 and 30. Standard deviation tells us which situation we are in.

### What is a z-score?

A z-score answers one question: **"How many standard deviations away from normal is this value?"**

Formula: `z = (value − mean) / standard_deviation`

Plain words: "This week is 4 standard deviations above normal." A z-score of 0 means perfectly normal. A z-score of 1 or 2 means slightly high — happens all the time. A z-score of 3 or more means *very* unusual. We will use **z > 3** as our alarm threshold.

Explain it to a non-engineer like this: *"It's a weirdness score. Zero is normal. Three or more means something almost never seen before."*

### What is a rolling mean?

The mean of only the **last N weeks**, recomputed each week as the window slides forward. We use rolling statistics because "normal" changes over time — a car model gets older, complaint volume drifts. Comparing this week to the last 8 weeks is fairer than comparing it to all of history.

### What is unsupervised learning?

Supervised learning needs labeled examples: "this email is spam, this one is not." Unsupervised learning has **no labels**. Nobody tells the model which weeks are anomalies — it must find unusual patterns by itself. Both methods in this phase are unsupervised. That is why we can use them at all: nobody ever labeled NHTSA weeks as "spike" or "normal".

### What is Isolation Forest?

An algorithm that finds anomalies by trying to **isolate** points.

Analogy: imagine people standing in a field. Most stand in one big crowd; a few stand far away alone. You separate people by drawing random fences. A person standing alone gets fenced off in 1–2 cuts. A person deep inside the crowd needs many, many cuts. **Easy to isolate = anomaly.** Isolation Forest builds many random "fence trees" and scores each point by how quickly it gets isolated.

Its advantage over z-score: z-score looks at **one number** (complaint count). Isolation Forest can look at **several numbers at once** — count, fire reports, crash reports, text length. A week might look normal on each feature alone but weird in combination.

### What is the contamination parameter?

Isolation Forest asks you up front: "Roughly what fraction of the data do you expect to be anomalies?" That fraction is `contamination`. Set `contamination=0.05` and it will flag about 5% of weeks. It is a knob you must justify, not a magic number — we will pick a small value (2–5%) because real spikes are rare, and we will say so out loud in interviews.

---

## Step-by-step walkthrough

Plan: Day 1 — prepare weekly data. Day 2 — z-score baseline. Day 3 — Isolation Forest. Day 4 — comparison chart and the final module. Each "day" is a 2–3 hour session; take more sessions if you need them.

### Day 1 — Build the weekly counts table

We cannot detect weekly spikes until we have weekly counts. Raw data is one row per complaint; we need one row per (component, week).

Open a terminal in Zed and activate your environment:

```sh
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
mkdir -p src/ml
touch src/ml/__init__.py
```

First, explore in a throwaway script. Create `scratch_weekly.py` in the project root:

```python
# scratch_weekly.py — exploration only, delete later
import duckdb                       # the database engine our data lives in
import pandas as pd                 # tables in Python

# Open the database file created in Phase 1.
con = duckdb.connect("data/nhtsa.duckdb")

# Count complaints per component per week for one vehicle.
# date_trunc('week', ...) snaps every date to the Monday of its week,
# so all complaints in the same week share one date.
df = con.execute("""
    SELECT
        component,
        date_trunc('week', date_received) AS week,
        COUNT(*) AS n_complaints
    FROM complaints
    WHERE make = 'CHEVROLET'
    GROUP BY component, week
    ORDER BY component, week
""").fetchdf()                      # fetchdf() returns a pandas DataFrame

con.close()                         # always close the connection

print(df.head(20))                  # peek at the first 20 rows
print("Rows:", len(df))             # how many (component, week) pairs exist
print("Components:", df["component"].nunique())  # how many distinct components
```

Run it:

```sh
python scratch_weekly.py
```

**Expected output:** a table like:

```
        component       week  n_complaints
0  AIR BAGS           2018-01-01      3
1  AIR BAGS           2018-01-08      1
...
Rows: 2147
Components: 38
```

Exact numbers depend on your 5 vehicles. The important check: counts per week look plausible (single digits to low tens, with occasional bigger numbers).

**One trap to fix now:** weeks with **zero** complaints do not appear at all — `GROUP BY` cannot count rows that don't exist. Missing weeks would distort the rolling mean (it would only ever see busy weeks). We fix it in pandas by re-indexing each component onto a complete weekly calendar and filling gaps with 0. The code in Day 2 does this; just understand *why*.

**If something goes wrong:**

- `duckdb.IOException: Could not open file` — you are not in the project root, or the file is at a different path. Run `ls data/` to check the filename.
- `Catalog Error: Table 'complaints' does not exist` — your Phase 1 ingestion wrote to a different table name. Run `con.execute("SHOW TABLES").fetchdf()` to list tables.
- `Binder Error` on `date_received` — your column may be stored as text. Use `date_trunc('week', CAST(date_received AS DATE))`.

### Day 2 — The z-score baseline (the famous ~20 lines)

This is the heart of the phase. Type it yourself — do not paste. Create `scratch_zscore.py`:

```python
# scratch_zscore.py — z-score spike detection on ONE component
import duckdb
import pandas as pd

con = duckdb.connect("data/nhtsa.duckdb")
df = con.execute("""
    SELECT date_trunc('week', date_received) AS week,
           COUNT(*) AS n
    FROM complaints
    WHERE make = 'CHEVROLET' AND component LIKE '%BATTERY%'
    GROUP BY week ORDER BY week
""").fetchdf()
con.close()

# --- Fix the missing-weeks problem ---
df = df.set_index("week")                                  # weeks become the index
full = pd.date_range(df.index.min(), df.index.max(),       # every week from first
                     freq="W-MON")                         # to last, no gaps
df = df.reindex(full, fill_value=0)                        # missing weeks -> 0 complaints
df.index.name = "week"

# --- The actual baseline: ~10 lines ---
window = 8                                                  # "normal" = the last 8 weeks
# shift(1) means: when scoring THIS week, only use PAST weeks.
# Without shift, a huge spike would inflate its own mean and hide itself.
df["mean"] = df["n"].shift(1).rolling(window).mean()        # rolling average of past 8 weeks
df["std"]  = df["n"].shift(1).rolling(window).std()         # rolling spread of past 8 weeks
df["std"]  = df["std"].clip(lower=1.0)                      # never divide by ~0 (quiet weeks)
df["z"]    = (df["n"] - df["mean"]) / df["std"]             # the weirdness score
df["is_spike"] = df["z"] > 3.0                              # alarm: more than 3 std above normal

print(df[df["is_spike"]][["n", "mean", "z"]])               # show only flagged weeks
print(f"\nFlagged {df['is_spike'].sum()} of {len(df)} weeks")
```

Line-by-line, the three ideas that matter:

1. **`shift(1)`** — score this week using only the *past*. This is your first taste of temporal discipline, the skill the whole backtest (Phase 7) is built on. The future must never leak into the past.
2. **`clip(lower=1.0)`** — if 8 quiet weeks are all `[0,0,1,0,0,0,1,0]`, the standard deviation is nearly 0, and dividing by almost-zero makes any tiny bump explode into z=50. Flooring the std at 1.0 keeps scores sane.
3. **`z > 3.0`** — the threshold. 3 is the classic choice ("three-sigma rule"). Try 2.5 and 4.0 too and watch the number of flagged weeks change. There is no perfect value; there is a *defensible* value.

```sh
python scratch_zscore.py
```

**Expected output:** a handful of flagged weeks (often well under 10% of all weeks). If you chose the Chevrolet Bolt and a battery-related component, you should see spikes in 2020–2021 — that is the famous battery-fire period before the real recall. **If you see that, stop and enjoy it: your 20 lines just found a real defect signal.**

**If something goes wrong:**

- *Zero spikes flagged*: your component filter may match nothing. Print `df["n"].describe()` — if the max is 2, pick a busier component. List them: `SELECT component, COUNT(*) FROM complaints GROUP BY component ORDER BY 2 DESC`.
- *Almost every week flagged*: you probably forgot `shift(1)` or the std clip. Re-check those two lines.
- *NaN in the first 8 rows of `z`*: normal. A rolling window of 8 needs 8 past weeks before it can compute. Those rows simply can't be scored.

### Day 3 — Isolation Forest on multi-feature weekly aggregates

The z-score sees one number per week. Now we give a model several numbers per week. Create `scratch_iforest.py`:

```python
# scratch_iforest.py — Isolation Forest on multi-feature weekly data
import duckdb
import pandas as pd
from sklearn.ensemble import IsolationForest   # the model, from scikit-learn

con = duckdb.connect("data/nhtsa.duckdb")
# This time we aggregate SEVERAL features per week, not just the count.
df = con.execute("""
    SELECT
        date_trunc('week', date_received) AS week,
        COUNT(*)                          AS n,           -- complaint volume
        SUM(CASE WHEN fire  THEN 1 ELSE 0 END) AS n_fire, -- fire reports that week
        SUM(CASE WHEN crash THEN 1 ELSE 0 END) AS n_crash,-- crash reports that week
        AVG(LENGTH(summary))              AS avg_len      -- avg complaint text length
    FROM complaints
    WHERE make = 'CHEVROLET' AND component LIKE '%BATTERY%'
    GROUP BY week ORDER BY week
""").fetchdf()
con.close()

# Fill missing weeks with zeros, same trick as Day 2.
df = df.set_index("week")
full = pd.date_range(df.index.min(), df.index.max(), freq="W-MON")
df = df.reindex(full, fill_value=0)
df.index.name = "week"

features = ["n", "n_fire", "n_crash", "avg_len"]   # the columns the model sees

model = IsolationForest(
    n_estimators=200,        # number of random "fence trees" — more = more stable
    contamination=0.05,      # we expect ~5% of weeks to be anomalous
    random_state=42,         # fixed seed so results repeat exactly every run
)
# fit_predict learns what "normal" looks like AND labels each week:
#   -1 = anomaly, 1 = normal  (that's sklearn's convention)
df["if_label"] = model.fit_predict(df[features])
df["is_spike_if"] = df["if_label"] == -1

# score_samples gives a continuous anomaly score (lower = weirder),
# useful later for ranking alerts instead of a yes/no answer.
df["if_score"] = model.score_samples(df[features])

print(df[df["is_spike_if"]][features])
print(f"\nIsolation Forest flagged {df['is_spike_if'].sum()} of {len(df)} weeks")
```

Notes on the choices:

- **`contamination=0.05`** directly controls how many weeks get flagged. This is both its convenience and its weakness: you are *telling* the model the answer rate. Be ready to defend the number ("real defect spikes are rare; 5% was already generous").
- **`random_state=42`** — the forest uses randomness; fixing the seed makes your results reproducible. Any number works; 42 is just tradition.
- *If a fire/crash column errors* (`Binder Error`): your Phase 1 schema may store flags as text `'Yes'/'No'` or as 0/1 integers. Check with `SELECT DISTINCT fire FROM complaints LIMIT 5` and adapt: `CASE WHEN fire = 'Yes' THEN 1 ELSE 0 END` or simply `SUM(fire)`.

```sh
python scratch_iforest.py
```

**Expected output:** roughly 5% of weeks flagged (that is contamination doing its job). Compare the flagged dates to Day 2: many will overlap. Watch for weeks Isolation Forest caught that z-score missed — typically weeks where the raw count was only mildly high but fire reports jumped. That is the multi-feature advantage made visible.

### Day 4 — The real module: both methods + comparison chart

Now assemble everything into the shipping artifact. Create `src/ml/anomaly.py`:

```python
"""Phase 3 — per-component weekly spike detection.

Two methods on the same weekly data:
  1. z-score baseline   (simple, transparent, one feature)
  2. Isolation Forest   (multi-feature, from scikit-learn)

Run:  python -m src.ml.anomaly --make CHEVROLET --component BATTERY
"""
import argparse                                  # read command-line options
import duckdb
import pandas as pd
import matplotlib
matplotlib.use("Agg")                            # render to file, no GUI window needed
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest

DB_PATH = "data/nhtsa.duckdb"


def load_weekly(make: str, component: str) -> pd.DataFrame:
    """One row per week, with count + severity features, zero-filled gaps."""
    con = duckdb.connect(DB_PATH, read_only=True)        # read_only: we never write here
    df = con.execute("""
        SELECT date_trunc('week', date_received) AS week,
               COUNT(*) AS n,
               SUM(CASE WHEN fire  THEN 1 ELSE 0 END) AS n_fire,
               SUM(CASE WHEN crash THEN 1 ELSE 0 END) AS n_crash,
               AVG(LENGTH(summary)) AS avg_len
        FROM complaints
        WHERE make = ? AND component LIKE ?
        GROUP BY week ORDER BY week
    """, [make, f"%{component}%"]).fetchdf()             # ? params: safe, no string pasting
    con.close()
    if df.empty:
        raise ValueError(f"No complaints for make={make} component~{component}")
    df = df.set_index("week")
    full = pd.date_range(df.index.min(), df.index.max(), freq="W-MON")
    df = df.reindex(full, fill_value=0)                  # weeks with 0 complaints exist now
    df.index.name = "week"
    return df


def zscore_detect(df: pd.DataFrame, window: int = 8, threshold: float = 3.0) -> pd.DataFrame:
    """Baseline: flag weeks whose count is `threshold` std-devs above the
    rolling mean of the previous `window` weeks. Past-only via shift(1)."""
    out = df.copy()
    out["mean"] = out["n"].shift(1).rolling(window).mean()
    out["std"] = out["n"].shift(1).rolling(window).std().clip(lower=1.0)
    out["z"] = (out["n"] - out["mean"]) / out["std"]
    out["spike_z"] = out["z"] > threshold
    return out


def iforest_detect(df: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    """Isolation Forest on multi-feature weekly aggregates."""
    out = df.copy()
    feats = ["n", "n_fire", "n_crash", "avg_len"]
    model = IsolationForest(n_estimators=200,
                            contamination=contamination,
                            random_state=42)
    out["spike_if"] = model.fit_predict(out[feats]) == -1   # -1 means anomaly
    out["if_score"] = model.score_samples(out[feats])       # lower = weirder
    return out


def plot_comparison(df: pd.DataFrame, title: str, path: str) -> None:
    """Timeline of weekly counts with both methods' spikes marked."""
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(df.index, df["n"], color="steelblue", lw=1, label="complaints/week")
    z = df[df["spike_z"]]                                    # z-score detections
    f = df[df["spike_if"]]                                   # forest detections
    ax.scatter(z.index, z["n"], color="red", marker="o", s=70,
               zorder=3, label=f"z-score spike (n={len(z)})")
    ax.scatter(f.index, f["n"], facecolors="none", edgecolors="orange",
               marker="s", s=130, zorder=3,
               label=f"Isolation Forest spike (n={len(f)})")
    ax.set_title(title)
    ax.set_xlabel("week")
    ax.set_ylabel("complaints")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)                               # write the PNG
    print(f"Chart saved -> {path}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--make", default="CHEVROLET")
    p.add_argument("--component", default="BATTERY")
    args = p.parse_args()

    df = load_weekly(args.make, args.component)
    df = zscore_detect(df)
    df = iforest_detect(df)

    both = df["spike_z"] & df["spike_if"]                    # weeks both methods agree on
    print(f"z-score spikes:  {df['spike_z'].sum()}")
    print(f"iForest spikes:  {df['spike_if'].sum()}")
    print(f"agree on:        {both.sum()} weeks")
    print("\nWeeks flagged by Isolation Forest ONLY (the interesting ones):")
    print(df[df["spike_if"] & ~df["spike_z"]][["n", "n_fire", "n_crash"]])

    plot_comparison(df, f"{args.make} / {args.component} — weekly complaint spikes",
                    f"anomaly_{args.make}_{args.component}.png")


if __name__ == "__main__":
    main()
```

Run it as a module (this makes the `src.` imports work later):

```sh
python -m src.ml.anomaly --make CHEVROLET --component BATTERY
open anomaly_CHEVROLET_BATTERY.png
```

**Expected output:** the spike counts for both methods printed, the agreement count, the "Isolation-Forest-only" table, and a PNG. On the chart: a blue complaint line, red dots (z-score spikes), orange squares (forest spikes). Many marks overlap; some don't. **The non-overlapping marks are your interview story.** Look at 2–3 of them and write one sentence each in a notes file: was the extra detection sensible (fire reports jumped) or noise?

Now run it for at least 3 different make/component pairs. Delete the two scratch files when done:

```sh
rm scratch_weekly.py scratch_zscore.py scratch_iforest.py
```

**If something goes wrong:**

- `ModuleNotFoundError: No module named 'src'` — run from the project root with `python -m src.ml.anomaly`, not `python src/ml/anomaly.py`. Also confirm `src/__init__.py` and `src/ml/__init__.py` exist.
- Empty/odd chart — `print(df.head())` first; if `n` is all zeros, your component filter matched a near-empty component.
- `ValueError: Input contains NaN` from IsolationForest — `avg_len` can be NaN if some summaries are NULL. Add `out[feats] = out[feats].fillna(0)` before fitting.

---

## Self-test checkpoint

Try to answer before reading the answers.

**Q1. What is a z-score, in one sentence a non-engineer understands?**
A: It's a weirdness score — how far above or below normal this week is, measured in units of the usual ups-and-downs; 0 is normal, 3+ is almost never seen.

**Q2. Why do we use a *rolling* mean instead of the all-time mean?**
A: "Normal" changes over time. A vehicle's complaint volume drifts as it ages and as more units are sold. The last 8 weeks describe today's normal better than all of history.

**Q3. Why is `shift(1)` in the rolling calculation so important?**
A: It makes each week scored only against *past* weeks. Without it, a giant spike raises its own mean and partially hides itself — and we'd be leaking future information into the score, which would invalidate the Phase 7 backtest.

**Q4. What does `contamination=0.05` mean, and why is it a weakness?**
A: It tells Isolation Forest to flag about 5% of points as anomalies. It's a weakness because you're dictating the anomaly rate instead of discovering it — if real anomalies are 1% of weeks, you'll flag normal weeks too.

**Q5. Why is this unsupervised learning?**
A: No one ever labeled weeks as "spike" or "normal". Both methods find unusual patterns using only the data's own structure, no answer key.

**Q6. Name one concrete advantage Isolation Forest has over the z-score baseline.**
A: It looks at several features at once. A week with a mildly high count but a sharp jump in fire reports can be flagged even though the count alone wouldn't trip the z-threshold.

**Q7. Why floor the standard deviation at 1.0?**
A: During very quiet stretches the std is nearly zero, and dividing by almost-zero turns any tiny bump into an enormous z-score — endless false alarms.

**Q8. Your detector flags a week. Does that prove a defect?**
A: No. It proves the week is statistically unusual and worth investigating. Confirming a defect needs reading the complaints (Phases 4–5 group them, Phase 8 reports on them).

---

## Common beginner mistakes

1. **Forgetting zero-complaint weeks.** `GROUP BY` skips weeks with no rows. Without re-indexing onto a full weekly calendar, your rolling mean only ever sees busy weeks and your baseline is inflated. Always `reindex(...).fillna(0)`.
2. **Letting the spike pollute its own baseline.** Skipping `shift(1)` means this week's value is inside its own rolling mean. Big spikes get diluted and missed.
3. **Treating contamination as truth.** Setting `contamination=0.1` and then reporting "the model found 10% anomalies" is circular — *you* told it 10%. Say instead: "I asked it for its top 5% weirdest weeks."
4. **No `random_state`.** Isolation Forest is random. Without a fixed seed, every run gives slightly different flags and you can't reproduce your own results — fatal for the backtest later.
5. **Pooling all components into one series.** A spike in BRAKES can be hidden by a quiet week in AIR BAGS if you sum them. Detect per component — that's why the function takes a `component` argument.
6. **Believing the fancier model must be better.** Sometimes the z-score catches everything Isolation Forest does, with full transparency. Noticing and *saying* that is the senior signal — Rule #2 of the master plan.

---

## Definition of done

Matching the master plan's Phase 3 done-criteria:

- [ ] `src/ml/anomaly.py` exists, runs from a clean shell with one command, and contains BOTH methods.
- [ ] The comparison chart (PNG) marks z-score and Isolation Forest spikes on the same timeline.
- [ ] You ran it on at least 3 make/component pairs.
- [ ] You can explain a z-score to a non-engineer in one sentence (Q1 above), without notes.
- [ ] You can articulate **one concrete case** where Isolation Forest beat the baseline — or honestly say it didn't, and why.
- [ ] You typed every line yourself and can explain `shift(1)`, `clip(lower=1.0)`, and `contamination` if woken at 3 a.m.
- [ ] Scratch files deleted; module committed to git.

---

## Interview checkpoint

**Q: "Walk me through your anomaly detection approach."**

Model answer: *"I started with a z-score baseline before Isolation Forest, because if a simple method works you don't need a complex one. The baseline is about 20 lines: per component, compute a rolling 8-week mean and standard deviation using only past weeks, and flag any week more than 3 standard deviations above its own recent normal. Then I added Isolation Forest over multi-feature weekly aggregates — counts plus fire and crash report rates and text length — because some emerging issues show up as a shift in severity mix before raw volume jumps. I compared both on the same timeline: they agreed on the big spikes, and the forest additionally caught weeks where fire reports rose while counts stayed modest. The z-score stays in the system as a transparent first line; the forest adds the multivariate view."*

**Likely follow-up — "Why threshold 3? Why contamination 5%?"**: *"Three sigma is a standard rarity bar and I verified the flag rate it produced was sensible on my data; contamination 5% was chosen to be deliberately generous since real spikes are rare — both are tunable, and in Phase 7 I tune them against measured backtest precision instead of gut feel."*

---

## What's next

**Phase 4 → `phase4_embeddings.md`**: the detector tells you *when* something is wrong; embeddings start telling you *what* — by turning complaint text into numbers a machine can compare.
