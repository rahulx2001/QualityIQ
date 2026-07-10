# Feature Importance & Datadog Monitoring — Complete Execution Guide

> This guide maps exactly to your `feature_importance.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, **what to infer**, and **how it connects to monitoring production systems**.

---

## 🧭 Big Picture: Why Feature Importance & Monitoring?

After training XGBoost, we must not treat it as a black box. Evaluators in interviews want to see you explain **WHY** a model makes decisions:
- "The model predicted Critical because the ticket mentions fire/smoke (safety mention), has 5 negative words, and the caps ratio is 0.4."

In addition, once your pipeline is deployed in production and calls Claude's API, you need monitoring to trace costs, latency, and cache hits. This guide covers both: extracting explainable ML metrics and instrumenting Datadog for production LLM observability.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `models/xgboost_severity_model.pkl` | `severity_classification.ipynb` | Trained XGBoost model |
| `models/feature_columns.pkl` | `severity_classification.ipynb` | List of 20 feature names |
| `data/processed/features.csv` | `feature_engineering.py` | Tabular ticket features |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
Explain that this notebook performs feature importance diagnostics on the trained severity classification model. It ranks global feature importance, aggregates them into logical functional groups, calculates class-specific feature importances, and plots publication-quality graphs. Additionally, it details how to integrate Datadog LLM monitoring for production API tracing.

---

### 💻 Cell 2 — Imports & Setup

**What to do:**
```python
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (12, 6)

print("✅ Imports successful")
```

**Why these libraries?**
We reuse standard visualization and model evaluation libraries to keep our plotting styles consistent with our previous notebooks.

---

### 📘 Cell 3 — Global Feature Importance Markdown

**What to write:**
Brief explanation that we are loading our trained model and printing the raw feature importances to see which features the tree splits relied on most.

---

### 💻 Cell 4 — Load Model & Calculate Importance

**What to do:**
```python
model = joblib.load("models/xgboost_severity_model.pkl")
feature_cols = joblib.load("models/feature_columns.pkl")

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

**What to infer:**
Identify which text features (e.g. `has_safety_mention`) or metadata features (e.g. `product_category_encoded`) are in the top 5. If features like `month` have high scores, it suggests temporal leaks or seasonal correlations.

---

### 📘 Cell 5 — Grouped Feature Importance Explanation Markdown

**What to write:**
Explain that individual features can be noisy. Grouping them into high-level categories (Text Sentiment, Text Structure, Product Info, Context, and History) gives a cleaner picture of what the model values most.

---

### 💻 Cell 6 — Calculate Group Importance

**What to do:**
```python
feature_groups = {
    "Text Sentiment": ["negative_word_count", "urgency_word_count", "has_safety_mention"],
    "Text Structure": ["text_length", "word_count", "exclamation_count", "question_count", "caps_ratio"],
    "Product Info": ["product_category_encoded", "product_name_encoded", "component_encoded"],
    "Context": ["region_encoded", "source_encoded", "month", "day_of_week", "is_weekend"],
    "History": ["product_complaint_rate", "component_complaint_rate", "weekly_count", "is_repeat_encoded"],
}

group_importances = {}
for group_name, features in feature_groups.items():
    group_imp = sum(feat_imp[feat_imp["feature"].isin(features)]["importance"])
    group_importances[group_name] = round(group_imp, 4)

sorted_groups = sorted(group_importances.items(), key=lambda x: x[1], reverse=True)
print("\n📊 Feature Group Importance:")
for name, imp in sorted_groups:
    bar = "█" * int(imp * 50)
    print(f"  {name:20s} {imp:.4f} {bar}")
```

**What to infer:**
Does "Text Sentiment" dominate? If yes, it proves customer wording is the strongest driver. If "Product Info" dominates, it suggests specific models represent inherent risks regardless of text sentiment.

---

### 📘 Cell 7 — Per-Class Feature Importance Explanation Markdown

**What to write:**
Explain that global feature importance shows what matters overall, but what drives a "Critical" prediction might differ from what drives a "Low" prediction. To discover this, we train binary XGBoost models for each class (Low vs Rest, Medium vs Rest, Critical vs Rest) and look at their individual feature rankings.

---

### 💻 Cell 8 — Calculate Per-Class Feature Importance

**What to do:**
```python
from sklearn.model_selection import train_test_split
import xgboost as xgb
import warnings
warnings.filterwarnings("ignore")

df = pd.read_csv("data/processed/features.csv")
X = df[feature_cols].fillna(0)
y = df["severity_encoded"]

per_class_importance = {}
for class_val, class_name in [(0, "Low"), (1, "Medium"), (2, "Critical")]:
    y_binary = (y == class_val).astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y_binary, test_size=0.2, random_state=42)
    
    binary_model = xgb.XGBClassifier(n_estimators=100, max_depth=5, random_state=42, verbosity=0)
    binary_model.fit(X_train, y_train, verbose=False)
    
    per_class_importance[class_name] = dict(zip(feature_cols, binary_model.feature_importances_))
    
    top5 = sorted(zip(feature_cols, binary_model.feature_importances_), key=lambda x: x[1], reverse=True)[:5]
    print(f"\n🎯 Top 5 features for predicting {class_name}:")
    for feat, imp in top5:
        print(f"   {feat:30s} {imp:.4f}")
```

**What to infer:**
- For `Low`, `text_length` or `word_count` should show high importance (short sentences indicate minor concerns).
- For `Critical`, `has_safety_mention` and `urgency_word_count` should stand out as dominant features.

---

### 📘 Cell 9 — Publication-Quality Plot Explanation Markdown

**What to write:**
We will generate a 3-panel horizontal bar chart showing the feature importances for each of the three severity classes side-by-side, color-coding them to match our visual design system (green for Low, orange for Medium, red for Critical).

---

### 💻 Cell 10 — Generate Multi-Panel Visualizations

**What to do:**
```python
fig, axes = plt.subplots(1, 3, figsize=(18, 8), sharey=True)

for ax, (class_name, importances_dict) in zip(axes, per_class_importance.items()):
    sorted_feats = sorted(importances_dict.items(), key=lambda x: x[1])
    names = [f[0] for f in sorted_feats]
    values = [f[1] for f in sorted_feats]
    
    color = {"Low": "#4CAF50", "Medium": "#FF9800", "Critical": "#F44336"}[class_name]
    ax.barh(names, values, color=color, edgecolor="black", linewidth=0.3)
    ax.set_title(f"{class_name} Severity", fontsize=14, fontweight="bold")
    ax.set_xlabel("Importance")

fig.suptitle("Feature Importance by Severity Class", fontsize=16, fontweight="bold", y=1.02)
plt.tight_layout()

os.makedirs("data/processed", exist_ok=True)
plt.savefig("data/processed/feature_importance_by_class.png", dpi=150, bbox_inches="tight")
plt.show()
print("✅ Saved to data/processed/feature_importance_by_class.png")
```

---

### 📘 Cell 11 — Datadog LLM Monitoring Introduction Markdown

**What to write:**
Explain why Datadog is crucial for production:
Calling LLMs like Claude can lead to cost overruns or slow response latencies. We monitor:
1. **API Latency**: How long Claude takes to reply.
2. **Tokens Used**: Tracks prompt size and completion size.
3. **Cost (USD)**: Calculates dollar cost per prompt execution.
4. **Cache Hits**: Observes if identical requests are being served from memory.

---

### 💻 Cell 12 — Datadog Client Code Instrumentation

**What to do:**
```python
# Show the code block that we insert into our production src/ai/claude_client.py file:
print("""
=== INSTRUMENTING src/ai/claude_client.py WITH DATADOG ===

import os
try:
    from datadog import initialize, statsd
    DD_API_KEY = os.getenv("DATADOG_API_KEY")
    if DD_API_KEY:
        initialize(api_key=DD_API_KEY)
        DATADOG_ENABLED = True
    else:
        DATADOG_ENABLED = False
except ImportError:
    DATADOG_ENABLED = False

# Call this block after each Claude completion:
if DATADOG_ENABLED:
    statsd.increment("claude.api.calls")
    statsd.histogram("claude.api.latency_ms", int(duration * 1000))
    statsd.histogram("claude.api.tokens_used", tokens_used)
    statsd.histogram("claude.api.cost_usd", cost_est)
    if cache_hit:
        statsd.increment("claude.cache.hits")
    else:
        statsd.increment("claude.cache.misses")
""")
```

---

### 📘 Cell 13 — Summary Markdown

**What to write:**
Summary of findings:
- Global feature importance identifies which properties affect the model most.
- Grouping features reveals dominant patterns (e.g. sentiment vs metadata).
- Class-specific modeling isolates what triggers critical safety alerts.
- Datadog monitors real-time cost, cache hit rate, and latency.

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Relying solely on global importance | Misses features that are extremely specific to one class | Always build per-class feature diagnostics |
| Ignoring Datadog initialization | Running the code without setting api keys crashes the model | Wrap Datadog imports in try/except blocks |
| Inconsistent color schemes | Charts become hard to read and look unprofessional | Set chart colors to match the app theme (green/orange/red) |
