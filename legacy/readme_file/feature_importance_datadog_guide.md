# Feature Importance & Datadog Monitoring — Complete Guide

> After training XGBoost, feature importance tells you **WHY** the model makes decisions. Datadog monitors your Claude API calls in production. This guide covers both.

---

## Part 1: Feature Importance Deep Dive

### 🧭 Why Feature Importance Matters

Imagine your model predicts a ticket as "Critical." Your manager asks: **"Why?"**

Without feature importance: "The model said so." (Unacceptable)  
With feature importance: "Because the ticket mentions fire/smoke (safety words), has 5 negative words, and the caps ratio is 0.4 indicating the customer typed in ALL CAPS." (Impressive)

**Feature importance = model explainability = interview gold.**

---

### Step 1: Basic Feature Importance (Already in Your Notebook)

You already created a bar chart of feature importance in `severity_classification.ipynb`. Here we go deeper.

**What the importance score means:**
XGBoost's `feature_importances_` shows how often each feature was used to split trees. Higher = more useful for separating Low/Medium/Critical.

```python
import joblib
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Load trained model
model = joblib.load("models/xgboost_severity_model.pkl")
feature_cols = joblib.load("models/feature_columns.pkl")

# Get importances
importances = model.feature_importances_
feat_imp = pd.DataFrame({
    "feature": feature_cols,
    "importance": importances
}).sort_values("importance", ascending=False)

print("🏆 Feature Importance Ranking:")
for i, (_, row) in enumerate(feat_imp.iterrows(), 1):
    bar = "█" * int(row["importance"] * 100)
    print(f"  {i:2d}. {row['feature']:30s} {row['importance']:.4f} {bar}")
```

---

### Step 2: Grouped Feature Importance

**Why group?** Individual features are useful, but grouping them tells a bigger story:

```python
# Define feature groups
feature_groups = {
    "Text Sentiment": ["negative_word_count", "urgency_word_count", "has_safety_mention"],
    "Text Structure": ["text_length", "word_count", "exclamation_count", "question_count", "caps_ratio"],
    "Product Info": ["product_category_encoded", "product_name_encoded", "component_encoded"],
    "Context": ["region_encoded", "source_encoded", "month", "day_of_week", "is_weekend"],
    "History": ["product_complaint_rate", "component_complaint_rate", "weekly_count", "is_repeat_encoded"],
}

# Calculate group importance
group_importances = {}
for group_name, features in feature_groups.items():
    group_imp = sum(feat_imp[feat_imp["feature"].isin(features)]["importance"])
    group_importances[group_name] = round(group_imp, 4)

# Sort and display
sorted_groups = sorted(group_importances.items(), key=lambda x: x[1], reverse=True)
print("\n📊 Feature Group Importance:")
for name, imp in sorted_groups:
    bar = "█" * int(imp * 50)
    print(f"  {name:20s} {imp:.4f} {bar}")
```

**What to infer and say in interviews:**

| If This Group Dominates | What It Means | Interview Quote |
|---|---|---|
| **Text Sentiment** | What the customer SAYS matters most | "The complaint language — especially safety words and negative sentiment — is the strongest predictor of severity" |
| **Text Structure** | HOW the customer writes matters | "Customers writing longer complaints with exclamation marks and ALL CAPS tend to report more severe issues" |
| **Product Info** | The product itself determines severity | "Certain products like refrigerators have inherently higher Critical rates due to safety concerns (compressor fires)" |
| **Context** | When/where matters | "Tickets from certain regions or filed via phone calls tend to be more severe" |
| **History** | Past patterns predict future | "Products with high historical complaint rates are more likely to have Critical tickets — suggesting systemic issues" |

---

### Step 3: Per-Class Feature Importance (Advanced)

**Why?** Global importance shows what matters overall. But what specifically drives "Critical" predictions vs "Low" predictions?

```python
# Train 3 separate binary classifiers to see per-class importance
from sklearn.model_selection import train_test_split
import xgboost as xgb

df = pd.read_csv("data/processed/features.csv")
X = df[feature_cols].fillna(0)
y = df["severity_encoded"]

per_class_importance = {}
for class_val, class_name in [(0, "Low"), (1, "Medium"), (2, "Critical")]:
    # Binary: this class vs all others
    y_binary = (y == class_val).astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y_binary, test_size=0.2, random_state=42)
    
    binary_model = xgb.XGBClassifier(n_estimators=100, max_depth=5, random_state=42, verbosity=0)
    binary_model.fit(X_train, y_train, verbose=False)
    
    per_class_importance[class_name] = dict(zip(feature_cols, binary_model.feature_importances_))
    
    # Top 5 features for this class
    top5 = sorted(zip(feature_cols, binary_model.feature_importances_), key=lambda x: x[1], reverse=True)[:5]
    print(f"\n🎯 Top 5 features for predicting {class_name}:")
    for feat, imp in top5:
        print(f"   {feat:30s} {imp:.4f}")
```

**What to infer:**
- "has_safety_mention" is top for Critical → makes sense (fire/smoke = Critical)
- "text_length" is top for Low → short, simple complaints are usually Low severity
- "product_name_encoded" matters for Medium → certain products have moderate failure patterns

---

### Step 4: Create Feature Importance Visualization for Dashboard

```python
# Create a publication-quality chart
fig, axes = plt.subplots(1, 3, figsize=(18, 8), sharey=True)

for ax, (class_name, importances) in zip(axes, per_class_importance.items()):
    sorted_feats = sorted(importances.items(), key=lambda x: x[1])
    names = [f[0] for f in sorted_feats]
    values = [f[1] for f in sorted_feats]
    
    color = {"Low": "#4CAF50", "Medium": "#FF9800", "Critical": "#F44336"}[class_name]
    ax.barh(names, values, color=color, edgecolor="black", linewidth=0.3)
    ax.set_title(f"{class_name} Severity", fontsize=14, fontweight="bold")
    ax.set_xlabel("Importance")

fig.suptitle("Feature Importance by Severity Class", fontsize=16, fontweight="bold", y=1.02)
plt.tight_layout()
plt.savefig("data/processed/feature_importance_by_class.png", dpi=150, bbox_inches="tight")
plt.show()
print("✅ Saved to data/processed/feature_importance_by_class.png")
```

---

## Part 2: Datadog LLM Monitoring

### 🧭 Why Datadog?

You're calling Claude's API in production. Without monitoring, you're flying blind:
- How much are API calls costing you per day?
- Is Claude responding slowly (latency spikes)?
- How often are responses served from cache vs fresh API calls?
- Is anyone abusing your API (too many calls)?

**Datadog gives you a dashboard with real-time answers to all these questions.**

**GitHub Student Pack gives you:** Free Datadog Pro account with 10 hosts, 500GB logs, and **100K LLM request monitoring**.

---

### Step 1: Sign Up for Datadog

1. Go to [education.github.com/pack](https://education.github.com/pack)
2. Find **Datadog** in the list
3. Click "Get access" → creates a free Pro account
4. Log into [app.datadoghq.com](https://app.datadoghq.com)
5. Go to **Integrations → API** → copy your **API key**

---

### Step 2: Install Datadog Client

```bash
.venv/bin/python3 -m pip install datadog
```

---

### Step 3: Add Monitoring to Claude Client

**Modify `src/ai/claude_client.py`** — add Datadog metrics to every Claude call:

```python
# Add these imports at the top
import os

# Try to import Datadog — gracefully skip if not configured
try:
    from datadog import initialize, statsd
    
    DD_API_KEY = os.getenv("DATADOG_API_KEY")
    if DD_API_KEY:
        initialize(api_key=DD_API_KEY, app_key=os.getenv("DATADOG_APP_KEY", ""))
        DATADOG_ENABLED = True
        print("✅ Datadog monitoring enabled")
    else:
        DATADOG_ENABLED = False
except ImportError:
    DATADOG_ENABLED = False
```

**Why `try/except`?** So your app doesn't crash if Datadog isn't installed or configured. Monitoring is optional — the core app works without it.

---

### Step 4: Add Metrics to the `call_claude` Function

In the existing `call_claude` function, **after** the Claude API call returns, add:

```python
# After getting the response, ADD these lines:

# ======= Datadog Metrics =======
if DATADOG_ENABLED:
    # Count: total number of Claude calls
    statsd.increment("claude.api.calls")
    
    # Histogram: how long each call takes (in milliseconds)
    statsd.histogram("claude.api.latency_ms", int(duration * 1000))
    
    # Histogram: how many tokens each call uses
    statsd.histogram("claude.api.tokens_used", tokens_used)
    
    # Histogram: estimated cost per call
    statsd.histogram("claude.api.cost_usd", cost_est)
    
    # Track cache hit vs miss
    if cache_hit:
        statsd.increment("claude.cache.hits")
    else:
        statsd.increment("claude.cache.misses")
    
    # Tag by use case (so you can filter in dashboard)
    tags = []
    if "cluster" in prompt.lower():
        tags.append("use_case:cluster_summary")
    elif "root cause" in prompt.lower() or "manufacturing" in prompt.lower():
        tags.append("use_case:root_cause")
    elif "anomaly" in prompt.lower() or "spike" in prompt.lower():
        tags.append("use_case:anomaly_explanation")
    elif "report" in prompt.lower() or "executive" in prompt.lower():
        tags.append("use_case:executive_report")
    else:
        tags.append("use_case:copilot_qa")
    
    statsd.increment("claude.api.calls_by_usecase", tags=tags)
```

**What each metric gives you in Datadog dashboard:**

| Metric | Type | What It Shows | Alert Threshold |
|---|---|---|---|
| `claude.api.calls` | Counter | Total API calls over time | >100/hour = possible abuse |
| `claude.api.latency_ms` | Histogram | Response time (p50, p95, p99) | p95 > 5000ms = Claude is slow |
| `claude.api.tokens_used` | Histogram | Token consumption per call | avg > 1000 = prompts too long |
| `claude.api.cost_usd` | Histogram | Cost per call and total | daily total > $1 = budget alert |
| `claude.cache.hits/misses` | Counter | Cache effectiveness | hit rate < 50% = cache isn't working |
| `claude.api.calls_by_usecase` | Tagged counter | Which features use Claude most | Identifies optimization targets |

---

### Step 5: Add Datadog Keys to `.env`

Add to your `.env` file:
```
DATADOG_API_KEY=your-datadog-api-key-here
DATADOG_APP_KEY=your-datadog-app-key-here
```

Add to `.env.example` (placeholder values for Git):
```
DATADOG_API_KEY=your-datadog-api-key-here
DATADOG_APP_KEY=your-datadog-app-key-here
```

---

### Step 6: Create a Datadog Dashboard

In Datadog UI (`app.datadoghq.com`):

1. Go to **Dashboards → New Dashboard**
2. Name it: "QualityIQ — Claude LLM Monitoring"
3. Add these widgets:

| Widget Type | Metric | Title |
|---|---|---|
| **Timeseries** | `claude.api.calls` | API Calls Over Time |
| **Timeseries** | `claude.api.latency_ms` (p50, p95) | Response Latency |
| **Query Value** | `sum:claude.api.cost_usd` (last 24h) | Today's Cost |
| **Pie Chart** | `claude.cache.hits` vs `claude.cache.misses` | Cache Hit Rate |
| **Top List** | `claude.api.calls_by_usecase` by tag | Calls by Use Case |
| **Query Value** | `sum:claude.api.tokens_used` (last 24h) | Total Tokens Today |

---

### Step 7: Set Up Alerts

In Datadog UI → **Monitors → New Monitor**:

**Alert 1: Daily Cost Exceeds $0.50**
```
Metric: sum:claude.api.cost_usd over last 24 hours
Alert threshold: > 0.50
Warning threshold: > 0.30
Notification: Email
```

**Alert 2: Latency Spike**
```
Metric: avg:claude.api.latency_ms over last 5 minutes
Alert threshold: > 5000
Message: "Claude API latency is above 5 seconds — possible API degradation"
```

**Alert 3: Cache Hit Rate Drop**
```
Formula: claude.cache.hits / (claude.cache.hits + claude.cache.misses) * 100
Alert threshold: < 30%
Message: "Cache hit rate dropped below 30% — check if DuckDB cache is working"
```

---

### Interview Talking Points for Datadog

**Q: "How do you monitor your LLM integration?"**
> "I use Datadog to track every Claude API call — latency (p50/p95), token usage, cost per request, and cache hit rate. I set up alerts for daily cost exceeding $0.50 and latency spikes above 5 seconds. The dashboard shows calls broken down by use case — cluster summarization, root cause analysis, anomaly explanation, and copilot Q&A."

**Q: "How do you control LLM costs?"**
> "Three layers: response caching in DuckDB so repeated prompts cost $0, a daily budget cap of $1 enforced in code, and Datadog alerts when spending approaches the limit. My cache hit rate is typically 60%+, meaning I avoid 60% of API calls entirely."

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Hardcoding Datadog API key | Key exposed in Git → security breach | Always use `.env` + `.gitignore` |
| Not using `try/except` for imports | App crashes if `datadog` package isn't installed | Gracefully degrade — monitoring is optional |
| Sending full prompt text as a tag | Datadog tags have a 200-char limit → error | Only send use_case category as tag |
| Forgetting to track cache hits | Can't measure cache effectiveness | Always track both hits AND misses |
| Not setting alerts | You discover cost overruns 3 days later | Set alerts on day 1 |
