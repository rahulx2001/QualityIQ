# Anomaly Detection Notebook — Complete Execution Guide

> This guide maps exactly to your `anomaly_detection.ipynb` notebook. Every cell is explained: **what to do**, **what the code means**, **why this approach**, **what to infer**, and **how it connects to Claude Integration**.

---

## 🧭 Big Picture: Why Anomaly Detection?

Your factory produces ~110 complaints per day on average. One day, you get 350. **That's an anomaly** — something went wrong in manufacturing, shipping, or a product batch.

Anomaly Detection answers: **"Which days had abnormally high defect rates, and what products/components caused the spike?"**

Your EDA already showed this visually (the μ+2σ chart). Now we **automate** it with Isolation Forest — a model that considers **multiple features simultaneously** (not just ticket count, but also severity, component diversity, regional spread, etc.).

### Why Isolation Forest? (Not just μ+2σ?)

| Method | Dimensions | Adapts? | Our use |
|---|---|---|---|
| **μ+2σ threshold** | 1 (ticket count only) | ❌ Fixed | EDA preview only |
| **Isolation Forest** | Multiple (count + severity + components + regions) | ✅ Learns from data | Production anomaly detection |

Example: A day might have normal ticket count (110) but abnormal severity (80% Critical) and all tickets are about one component. **μ+2σ would miss this** (ticket count is normal). **Isolation Forest catches it** (the combination of features is unusual).

### How Isolation Forest Works (No Math, Just Intuition)

Imagine a game of "20 Questions" for data points:
1. Pick a random feature (e.g., "ticket_count")
2. Pick a random split value (e.g., "above or below 150?")
3. Keep splitting until you isolate the data point alone

**Normal days** live in dense crowds (similar to many other days) → takes MANY splits to isolate them.  
**Anomaly days** stand out (very different from most days) → takes FEW splits to isolate them.

That's the entire algorithm! Points that are "easy to isolate" = anomalies.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/features.csv` | `feature_engineering.py` | 10K tickets with 22 engineered features |

**OR** you can use `data/processed/tickets_cleaned.csv` or even `data/raw/tickets.csv` — the notebook derives daily features from any of these.

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
Explain the goal: detect days and products with abnormally high complaint volumes or severity patterns.

Mention:
- **Method**: Isolation Forest (unsupervised — no labels needed)
- **Input**: Individual ticket data aggregated into daily summaries
- **Output**: Anomaly flags per day, anomaly timeline visualization, drill-down analysis

---

### 💻 Cell 2 — Imports & Load Data

**What to do:**
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os
import json

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (14, 6)

# Load data
df = pd.read_csv("data/processed/features.csv")  # or tickets_cleaned.csv
df["date"] = pd.to_datetime(df["date"])
print(f"✅ Loaded {len(df)} tickets")
print(f"   Date range: {df['date'].min().date()} → {df['date'].max().date()}")
```

**Why `matplotlib.dates`?**
For formatting date axis labels (e.g., "May 15" instead of "2025-05-15 00:00:00"). Without it, dates overlap and become unreadable.

**Why `StandardScaler`?**
Features have different scales: `ticket_count` is ~100-200, `avg_severity` is ~0-2, `unique_components` is ~5-15. Isolation Forest works better when features are on the same scale.

**Why `joblib`?**
For saving the trained model. `joblib` is better than `pickle` for scikit-learn models — faster and handles numpy arrays inside models more efficiently.

---

### 📘 Cell 3 — Daily Aggregation Explanation Markdown

**What to write:**
Explain that Isolation Forest works on **daily summaries**, not individual tickets.

We need to convert 10,000 individual tickets into ~90 daily rows, each with aggregated features:
- How many tickets were filed today?
- How severe were they on average?
- How many different components failed?
- How many unique products were affected?
- Was today higher or lower than the 7-day average?

This aggregation is critical — without it, Isolation Forest would look at individual tickets (which aren't anomalies by themselves).

---

### 💻 Cell 4 — Build Daily Feature Aggregation

**What to do:**
```python
# Severity numeric mapping
severity_map = {"Low": 0, "Medium": 1, "Critical": 2}
df["severity_score"] = df["severity"].map(severity_map)

# Aggregate by date
daily = df.groupby("date").agg(
    ticket_count=("ticket_id", "count"),
    avg_severity=("severity_score", "mean"),
    max_severity=("severity_score", "max"),
    critical_count=("severity_score", lambda x: (x == 2).sum()),
    unique_products=("product_name", "nunique"),
    unique_components=("component", "nunique"),
    unique_regions=("region", "nunique"),
    repeat_customer_pct=("is_repeat", "mean"),
).reset_index()

# Rolling averages (7-day trend)
daily = daily.sort_values("date")
daily["ticket_7day_avg"] = daily["ticket_count"].rolling(7, min_periods=1).mean()
daily["severity_7day_avg"] = daily["avg_severity"].rolling(7, min_periods=1).mean()
daily["ticket_deviation"] = daily["ticket_count"] - daily["ticket_7day_avg"]

print(f"✅ Daily aggregation: {len(daily)} days × {len(daily.columns)} features")
daily.head()
```

**What each aggregated feature means:**

| Feature | Example | Plain English | Why It Matters For Anomaly Detection |
|---|---|---|---|
| `ticket_count` | 142 | Total complaints today | A spike in raw volume = something broke |
| `avg_severity` | 1.2 | Average severity (0=Low, 2=Crit) | High severity day = safety concern |
| `critical_count` | 18 | Number of Critical tickets today | Many Critical tickets = urgent |
| `unique_products` | 8 | How many product lines had issues | If ALL products spike → systemic issue. If only 1 → product-specific |
| `unique_components` | 12 | How many different parts failed | One component spiking → batch defect |
| `ticket_deviation` | +45 | Today vs. 7-day average | A positive deviation = worse than usual |
| `repeat_customer_pct` | 0.35 | % of tickets from repeat complainers | High repeat % = unresolved chronic issue |

**Why rolling averages?**
A day with 150 tickets isn't anomalous if the previous 6 days also had 140-160. But 150 tickets after a week of 80-90 IS anomalous. The deviation from the rolling average captures this context.

**Why `lambda x: (x == 2).sum()` for critical_count?**
There's no built-in pandas aggregation for "count values equal to 2." Lambda functions let you write custom aggregations inline.

---

### 📘 Cell 5 — Isolation Forest Training Markdown

**What to write:**
Explain that we now have ~90 daily rows, each described by 10+ features. Isolation Forest will find the ~10% of days that are "unusual" across ALL these features simultaneously.

---

### 💻 Cell 5 — Train Isolation Forest

**What to do:**
```python
# Select features
feature_cols = [
    "ticket_count",
    "avg_severity",
    "critical_count",
    "unique_products",
    "unique_components",
    "ticket_deviation",
    "repeat_customer_pct",
]

X = daily[feature_cols].values

# Scale features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Train Isolation Forest
iso_forest = IsolationForest(
    contamination=0.1,
    random_state=42,
    n_estimators=200,
)

daily["anomaly_label"] = iso_forest.fit_predict(X_scaled)  # 1=normal, -1=anomaly
daily["anomaly_score"] = iso_forest.decision_function(X_scaled)  # lower=more anomalous

n_anomalies = (daily["anomaly_label"] == -1).sum()
print(f"Normal days:  {(daily['anomaly_label'] == 1).sum()}")
print(f"Anomaly days: {n_anomalies}")

anomaly_days = daily[daily["anomaly_label"] == -1].sort_values("anomaly_score")
print(f"\n🚨 Anomaly days:")
for _, row in anomaly_days.iterrows():
    print(f"   {row['date'].date()}: {row['ticket_count']:.0f} tickets, "
          f"severity={row['avg_severity']:.2f}, critical={row['critical_count']:.0f}")
```

**What each parameter means:**

| Parameter | Value | Plain English | Interview answer |
|---|---|---|---|
| `contamination=0.1` | Expect ~10% of days to be anomalies | For 90 days → ~9 anomaly days | "I set contamination to 0.1 based on domain knowledge — in manufacturing, ~10% of production days typically have quality issues" |
| `n_estimators=200` | Build 200 isolation trees | More trees = more stable results | "I used 200 trees for stable anomaly scoring" |
| `random_state=42` | Fixed random seed | Same results every run | "Reproducible results for validation" |

**What `fit_predict` returns:**
- `1` = normal day (hard to isolate = lives in the crowd)
- `-1` = anomaly day (easy to isolate = stands out)

**What `decision_function` returns:**
- A continuous score. More negative = more anomalous.
- Use this for ranking: "Which day was the MOST anomalous?"

**Why scale features before Isolation Forest?**
Without scaling: ticket_count ranges 80-350, avg_severity ranges 0.5-1.8. The model would focus almost entirely on ticket_count (bigger numbers dominate) and ignore severity. Scaling puts all features on equal footing.

---

### 📘 Cell 6 — Anomaly Visualization Markdown

**What to write:**
Explain that you're creating a two-panel chart:
1. **Top panel**: Daily ticket count timeline with anomaly days marked as red dots
2. **Bottom panel**: Anomaly scores per day (more negative = more anomalous)

---

### 💻 Cell 7 — Anomaly Timeline Visualization

**What to do:**
```python
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10), sharex=True)

normal = daily[daily["anomaly_label"] == 1]
anomalies_df = daily[daily["anomaly_label"] == -1]

# Top: Ticket volume + anomaly markers
ax1.plot(daily["date"], daily["ticket_count"], color="steelblue", linewidth=1.2, alpha=0.8)
ax1.fill_between(daily["date"], daily["ticket_count"], alpha=0.1, color="steelblue")
ax1.scatter(anomalies_df["date"], anomalies_df["ticket_count"], color="red", s=80, 
           zorder=5, edgecolors="darkred", label=f"Anomalies ({len(anomalies_df)})")

mean_val = daily["ticket_count"].mean()
ax1.axhline(y=mean_val, color="blue", linestyle="--", alpha=0.4, label=f"Mean: {mean_val:.0f}")
ax1.set_title("Daily Ticket Volume — Anomaly Detection", fontsize=14, fontweight="bold")
ax1.set_ylabel("Tickets per Day")
ax1.legend()

# Bottom: Anomaly scores
colors = ["red" if l == -1 else "steelblue" for l in daily["anomaly_label"]]
ax2.bar(daily["date"], daily["anomaly_score"], color=colors, alpha=0.7)
ax2.axhline(y=0, color="black", linestyle="-", alpha=0.3)
ax2.set_title("Anomaly Scores (more negative = more anomalous)", fontsize=14, fontweight="bold")
ax2.set_ylabel("Score")

ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax2.xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
```

**📊 Charts: Two-panel Anomaly Dashboard**

**What to infer from Top Panel:**
- Red dots on peaks = Isolation Forest correctly identified high-volume days
- Red dots NOT on peaks = the anomaly was about severity/component spread, not volume (this is the multi-dimensional advantage over μ+2σ)

**What to infer from Bottom Panel:**
- Tall red bars (most negative) = the most extreme anomalies
- Use these to prioritize investigation: "June 15 was the worst anomaly day"

---

### 💻 Cell 8 — Drill Down: What Caused Each Anomaly?

**What to do:**
```python
print("🔍 Anomaly Root Cause Drill-Down:\n")

for _, anomaly_row in anomaly_days.head(5).iterrows():
    date = anomaly_row["date"]
    day_tickets = df[df["date"] == date]
    
    print(f"━━━ {date.date()} — {len(day_tickets)} tickets ━━━")
    print(f"  Anomaly score: {anomaly_row['anomaly_score']:.3f}")
    
    print(f"  Top products:")
    for prod, count in day_tickets["product_name"].value_counts().head(3).items():
        print(f"    {prod}: {count}")
    
    print(f"  Top components:")
    for comp, count in day_tickets["component"].value_counts().head(3).items():
        print(f"    {comp}: {count}")
    
    print(f"  Severity: {dict(day_tickets['severity'].value_counts())}")
    print(f"  Regions: {dict(day_tickets['region'].value_counts())}")
    print()
```

**What to infer:**
- If one product dominates an anomaly day → **product-specific batch defect**
- If one component dominates → **component manufacturing issue**
- If one region dominates → **regional shipping/storage problem**
- If spread across everything → **systemic issue** (factory-wide)

**This is the data Claude will use later** to generate human-readable explanations like: "Motor complaints for SmartWash S200 spiked 250% on June 15, concentrated in Region South, suggesting a batch defect from the Pune manufacturing plant."

---

### 💻 Cell 9 — Save Anomaly Results

**What to do:**
```python
os.makedirs("data/processed", exist_ok=True)

daily.to_csv("data/processed/daily_anomalies.csv", index=False)

df["is_anomaly_day"] = df["date"].isin(anomaly_days["date"]).astype(int)
df.to_csv("data/processed/tickets_with_anomalies.csv", index=False)

joblib.dump(iso_forest, "data/processed/isolation_forest_model.pkl")
joblib.dump(scaler, "data/processed/anomaly_scaler.pkl")

print("✅ Saved daily_anomalies.csv")
print("✅ Saved tickets_with_anomalies.csv") 
print("✅ Saved Isolation Forest model + scaler")
```

**What you're saving:**

| File | Purpose | Used By |
|---|---|---|
| `daily_anomalies.csv` | ~90 daily rows with anomaly flags + scores | Claude anomaly explanation, dashboard |
| `tickets_with_anomalies.csv` | 10K tickets with `is_anomaly_day` flag | Dashboard drill-down |
| `isolation_forest_model.pkl` | Trained model for detecting new anomalies | FastAPI endpoint (production) |
| `anomaly_scaler.pkl` | Feature scaler (same scaling for new data) | FastAPI (must scale new data the same way) |

**Why save the scaler separately?**
When new daily data arrives in production, you need to scale it the SAME way the training data was scaled. If training data had mean=120 tickets/day and you scale new data independently, the model gets confused. The saved scaler remembers the training statistics.

---

## 🔗 How Anomaly Detection Connects to Next Steps

| Output | Used By | How |
|---|---|---|
| `daily_anomalies.csv` | Claude Integration | Claude reads anomaly day stats → generates explanation |
| `isolation_forest_model.pkl` | FastAPI | New daily data → model predicts if it's an anomaly |
| `is_anomaly_day` flag on tickets | Dashboard | Highlight anomaly-day tickets with a red badge |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Running Isolation Forest on individual tickets | Every ticket has noise — you get thousands of "anomalies" | Aggregate to daily level first |
| Forgetting to scale features | Model ignores low-magnitude features like avg_severity | Always use `StandardScaler` |
| Using `contamination=0.5` | Half of days marked as anomalies = useless | Start with 0.1 (10%), adjust based on domain knowledge |
| Not saving the scaler | New data in production is scaled differently → garbage predictions | Always save scaler alongside model |
| Only using ticket_count | Misses severity-based anomalies | Include severity, component, and regional features |
