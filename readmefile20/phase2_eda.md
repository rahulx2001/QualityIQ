# Phase 2 — Understand the Data: Exploratory Data Analysis (EDA)

**Part of Master Plan v2 — Phase 2 (Week 5)**

---

## What you will achieve

- Build one thorough notebook: `notebooks/01_eda.ipynb`.
- Chart **complaint volume over time** for each of your 5 vehicles — and see real recall events appear as spikes with your own eyes.
- Find the **top complained components** per vehicle.
- Study the **text length distribution** of complaints.
- Find and remove **duplicate** complaints, and handle **missing values** honestly.
- Measure **crash / fire / injury flag rates**.
- Be able to talk for 10 minutes about quirks you personally found in the data.

## Why this matters

Every ML interview opens with: **"Walk me through your data."** Most candidates have nothing real to say because they used a clean Kaggle dataset. You will have a real answer: how many complaints, which components dominate, how dirty the text is, how many duplicates you removed, and — the magic moment — a chart where the Bolt battery complaints visibly climb *before* the official 2020–2021 recall dates. That chart is a preview of the Phase 7 backtest. EDA is also self-defense: every later model is built on this data, and EDA is where you catch the problems (duplicates, missing dates, garbage rows) before they silently poison your models.

## Concepts explained simply

- **EDA (Exploratory Data Analysis)**: looking at the data before modeling it. Like a doctor's check-up before surgery: measure everything, look for anything strange.
- **Distribution**: the shape of "how often each value appears." If you measured the height of everyone in a city and drew a bar chart, that shape is the distribution. Most complaint texts are short, a few are extremely long — that shape tells you something.
- **Histogram**: the chart that shows a distribution. Values on the x-axis, "how many" on the y-axis.
- **Time series**: any value measured over time, in order. "Complaints per month" is a time series. Spikes and trends in it are exactly what Phase 3 will detect automatically.
- **Outlier**: a value far away from the rest. A complaint with 50,000 words, or a month with 10× normal volume. Outliers can be errors — or the most important signal in the dataset (a defect emerging!).
- **Duplicate**: the same record appearing more than once (same consumer's complaint loaded twice, or the same story re-submitted). Duplicates inflate counts and fool models, so we find and remove them.
- **Missing value**: an empty cell. In pandas it shows as `NaN` or `None`. You must decide per column: drop the row, fill it, or leave it and remember it's there. "Handle honestly" means: count them and write down your decision.
- **matplotlib**: the standard Python chart library. `plt.plot(x, y)` draws a line.
- **Jupyter notebook**: an interactive document mixing code, output, charts, and your notes. Perfect for EDA, because EDA is a conversation with the data.
- **Flag rate**: the percentage of complaints where a Y/N flag (crash, fire, injury) is "Y". These flags become the labels for the Phase 6 severity classifier.

## Step-by-step walkthrough

> One week: Day 1 setup + volume over time, Day 2 components, Day 3 text length + flags, Day 4 duplicates + missing values, Day 5 write up findings.

### Day 1 — Setup and the volume-over-time chart

Install what you need and start Jupyter:

```sh
# Go to the project, activate the venv
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate

# Install the EDA tools
pip install matplotlib jupyter

# Start Jupyter — it opens in your browser
jupyter notebook
```

In the browser, create a new notebook inside `notebooks/` and rename it `01_eda.ipynb`. First cell — load the data:

```python
import duckdb                            # to query the warehouse
import pandas as pd                      # tables in Python
import matplotlib.pyplot as plt          # charts

con = duckdb.connect("../data/warehouse.duckdb", read_only=True)  # notebook lives in notebooks/, so go up one level

# Pull the columns we need for EDA into a pandas DataFrame
df = con.sql("""
    SELECT ODINO,                        -- complaint ID
           MAKETXT  AS make,             -- manufacturer
           MODELTXT AS model,            -- model
           YEARTXT  AS model_year,       -- model year (text!)
           DATEA    AS date_received,    -- date NHTSA received it (YYYYMMDD text)
           COMPDESC AS component,        -- the complained component
           CRASH, FIRE, INJURED, DEATHS, -- severity flags / counts
           CDESCR   AS text              -- the free-text complaint
    FROM complaints
""").df()

print(df.shape)                          # (rows, columns) — how big is our world?
df.head(3)                               # peek at the first 3 rows
```

**Expected output:** a shape like `(15000, 11)` (your numbers will differ) and three readable rows.

Second cell — parse dates and chart volume per month per model:

```python
# Convert the YYYYMMDD text into real datetime objects.
# errors="coerce" turns unparseable values into NaT (missing) instead of crashing.
df["date_received"] = pd.to_datetime(df["date_received"], format="%Y%m%d", errors="coerce")

# How many dates failed to parse? Honest bookkeeping — write this number down.
print("unparseable dates:", df["date_received"].isna().sum())

# A month column: the date truncated to its month (Period type)
df["month"] = df["date_received"].dt.to_period("M")

# Count complaints per (model, month) and reshape so each model is one column
volume = df.groupby(["model", "month"]).size().unstack(level=0).fillna(0)

# Draw one line per model
volume.plot(figsize=(14, 6))             # wide chart, one colored line per model
plt.title("Complaints per month per model")
plt.ylabel("complaints")
plt.show()
```

**Expected output:** a multi-line chart. Look for spikes. Now overlay a known recall date:

```python
# Mark a real recall date on the chart (use the exact date you verified in Phase 1)
ax = volume.plot(figsize=(14, 6))
ax.axvline(pd.Period("2020-11", freq="M").ordinal, color="red", linestyle="--")  # Bolt battery recall era
plt.title("Complaints per month — red line = official recall announcement")
plt.show()
```

If complaints visibly climb **before** the red line — congratulations, you just saw the entire business case of this project on one chart. Screenshot it. It goes in the final README.

**If something goes wrong:**
- `FileNotFoundError` on the database → the notebook runs inside `notebooks/`, so the path is `../data/warehouse.duckdb`.
- `database is locked` → another script/notebook has the DuckDB file open for writing. Close it, or connect with `read_only=True` everywhere.
- The chart is unreadable spaghetti → plot one model at a time: `volume["BOLT EV"].plot()`.

### Day 2 — Top complained components

```python
# Top 15 components overall — what breaks most?
top = df["component"].value_counts().head(15)
print(top)

# As a horizontal bar chart (easier to read long names)
top.sort_values().plot(kind="barh", figsize=(10, 6))
plt.title("Top 15 complained components (all 5 vehicles)")
plt.show()

# Per vehicle: top 5 components each — different vehicles, different weaknesses
for model_name, group in df.groupby("model"):       # one group per model
    print(f"\n=== {model_name} ===")
    print(group["component"].value_counts().head(5))  # top 5 inside this model
```

**Expected output:** components like ELECTRICAL SYSTEM, brakes, engine, fuel/propulsion themes — and clear differences per vehicle (battery-related for the Bolt, engine for the Hyundai/Kia, etc.). Note: NHTSA component values are messy — some rows pack several components into one field. Write down quirks like this; they are your "10 minutes of data talk."

### Day 3 — Text length distribution and severity flags

```python
# Length of each complaint in characters; fill missing text with "" first
df["text_len"] = df["text"].fillna("").str.len()

# The numeric summary: min, max, average, quartiles
print(df["text_len"].describe())

# The distribution shape: histogram with 50 buckets
df["text_len"].plot(kind="hist", bins=50, figsize=(10, 5))
plt.title("Complaint text length distribution (characters)")
plt.xlabel("characters")
plt.show()

# Look at the extremes — outliers teach the most
print(df[df["text_len"] < 30]["text"].head(10))     # near-empty complaints
print(df.sort_values("text_len").iloc[-1]["text"][:500])  # start of the longest one
```

**Expected output:** a right-skewed histogram — most complaints a few hundred characters, a long tail of essays. You may also discover NHTSA truncates very long texts. Note everything.

Severity flags:

```python
# Flags are 'Y'/'N' text -> convert to True/False
for flag in ["CRASH", "FIRE"]:
    df[flag + "_bool"] = df[flag].fillna("N").eq("Y")   # True where value is 'Y'

# What fraction of complaints involve a crash or a fire?
print("crash rate:", round(df["CRASH_bool"].mean() * 100, 2), "%")
print("fire  rate:", round(df["FIRE_bool"].mean() * 100, 2), "%")

# Injuries/deaths are numbers stored as text -> convert, treat bad values as 0
df["injured_n"] = pd.to_numeric(df["INJURED"], errors="coerce").fillna(0)
print("complaints with at least one injury:", (df["injured_n"] > 0).sum())

# Fire rate per model — guess which model leads before you run this!
print(df.groupby("model")["FIRE_bool"].mean().sort_values(ascending=False))
```

**Expected output:** single-digit percentages — severe events are rare. **Remember this number.** It is the class imbalance that will make "95% accuracy" meaningless in Phase 6. You are meeting your future interview answer right now.

### Day 4 — Duplicates and missing values

```python
# 1) Exact ID duplicates — same complaint ID appearing twice (load artifacts)
print("duplicate ODINOs:", df.duplicated(subset=["ODINO"]).sum())

# 2) Same-text duplicates — identical stories filed multiple times
dupe_mask = df.duplicated(subset=["text"], keep=False) & df["text"].notna()
print("rows sharing identical text:", dupe_mask.sum())

# Read a few duplicate pairs — are they true copies or coincidence?
dupes = df[dupe_mask].sort_values("text")
print(dupes[["ODINO", "model", "date_received", "text"]].head(6))

# Remove: keep the first copy of each ID, then the first copy of each exact text
before = len(df)
df = df.drop_duplicates(subset=["ODINO"])         # ID-level dedupe
df = df.drop_duplicates(subset=["text"])          # exact-text dedupe (keeps one NaN-text row; fine for now)
print(f"removed {before - len(df)} duplicates; {len(df)} rows remain")
```

Missing values — count, decide, document:

```python
# Missing count per column, worst first
print(df.isna().sum().sort_values(ascending=False))

# Decisions (write yours in a markdown cell!):
# - missing text      -> useless for NLP phases -> drop those rows
# - missing date      -> useless for time series -> drop those rows
# - missing component -> KEEP, label "UNKNOWN" (still useful for text analysis)
df = df[df["text"].notna() & df["date_received"].notna()]   # drop unusable rows
df["component"] = df["component"].fillna("UNKNOWN")          # keep, but labeled
print("final clean shape:", df.shape)
```

Save the cleaned table back to the warehouse so every later phase starts from it:

```python
con_rw = duckdb.connect("../data/warehouse.duckdb")          # writable connection
con_rw.execute("DROP TABLE IF EXISTS complaints_clean")      # idempotent, as always
con_rw.execute("CREATE TABLE complaints_clean AS SELECT * FROM df")
con_rw.close()
```

**If something goes wrong:**
- `database is locked` when writing → close the read-only connection (`con.close()`) first, and shut down other notebooks using the file.
- Dedupe removed a shocking number of rows → investigate before accepting. Near-identical-but-not-exact texts are NOT caught here (that needs Phase 4 embeddings) — mention this honestly in your notes.

### Day 5 — Write the findings

At the top of `01_eda.ipynb`, add a markdown cell titled **"Findings"** with 8–12 bullets in your own words. Numbers, not adjectives. Example shape (yours will differ):

```markdown
## Findings
1. Dataset: NN,NNN complaints across 5 vehicles, 20XX–20XX.
2. Volume spike: [model] complaints rose ~Nx in the months BEFORE recall [ID].
3. Top component overall: ELECTRICAL SYSTEM (NN%).
4. Text length: median ~NNN chars; NN complaints under 30 chars (near-empty).
5. Duplicates: removed N,NNN (N.N%) — mostly exact-text re-submissions.
6. Missing: N% had no parseable date; dropped, documented.
7. Fire flag rate: N.N% overall; highest in [model] (N.N%) — class imbalance preview.
8. Quirk: component field sometimes packs multiple components into one value.
```

Restart the kernel and run all cells top to bottom (Kernel → Restart & Run All) — a notebook that only works in a magic cell order is broken. Then commit:

```sh
git add notebooks/01_eda.ipynb
git commit -m "Phase 2: EDA notebook with findings, complaints_clean table"
```

Finally, the real test: explain your findings out loud for 10 minutes — to a friend, or to your phone's voice recorder. Where you hesitate, you don't actually know it yet. Go back to that chart.

## Self-test checkpoint

1. What is a distribution, and what shape does complaint text length have?
2. Why are outliers in complaint volume potentially the most valuable rows, not errors?
3. How did you detect duplicates, and what kind of duplicates does your method MISS?
4. What did you do with rows missing a date, and why?
5. What is the fire flag rate in your data, and why must you remember it for Phase 6?
6. What did you see around the recall date on the volume chart, and why does it matter for Phase 7?
7. Name two quirks you found that are not in any tutorial.

<details>
<summary>Answers</summary>

1. The shape of how often each value occurs. Text length is right-skewed: most short, a long tail of very long complaints.
2. A volume spike can be a real-world defect emerging — exactly the signal the whole product is designed to catch.
3. `drop_duplicates` on complaint ID and on exact text. It misses near-duplicates with small wording differences (needs Phase 4 embeddings).
4. Dropped them — no date means no place on the timeline, and the project is fundamentally temporal. Decision documented in the notebook.
5. Your real number (likely low single digits). It's a class imbalance: a model predicting "no fire" always would score high accuracy while missing every fire — why accuracy alone is meaningless.
6. Complaints climbing before the official recall date — visual proof early warning is possible, which Phase 7 will measure precisely.
7. Your own answers — e.g., multi-component fields, truncated texts, near-empty complaints, ALL-CAPS records.

</details>

## Common beginner mistakes

1. **Charting before parsing dates.** Plotting against `YYYYMMDD` text gives garbage axes. Always `pd.to_datetime` first, and count the `errors="coerce"` failures.
2. **Deleting outliers automatically.** In this project, the outliers are often the product. Investigate before removing anything.
3. **Deduplicating blindly.** Always read a sample of "duplicates" before deleting — verify they are true copies.
4. **Filling missing values with whatever stops the error.** Filling dates with today or counts with 0 quietly corrupts the data. Decide per column; write the decision down.
5. **Notebooks that only run in a magic order.** Restart & Run All before committing — if it fails, fix the cell order.
6. **Charts without titles or labels.** Future-you (and interviewers) won't know what they show. Every chart: title + axis labels, no exceptions.

## Definition of done

- [ ] `notebooks/01_eda.ipynb` exists and runs top-to-bottom after a kernel restart.
- [ ] Volume-over-time chart per model, with at least one verified recall date marked.
- [ ] Top complained components — overall and per vehicle.
- [ ] Text length distribution with notes on the extremes.
- [ ] Duplicates found, samples read, removed; counts documented.
- [ ] Missing values counted; per-column decisions documented.
- [ ] Crash/fire/injury flag rates computed; class imbalance noted for Phase 6.
- [ ] `complaints_clean` table saved to DuckDB.
- [ ] A "Findings" section with 8–12 numeric bullets, and you can talk through them for 10 minutes without notes.

## What's next

Phase 3 — your first ML: a z-score baseline, then Isolation Forest, to automatically detect the complaint spikes you just found by eye.
