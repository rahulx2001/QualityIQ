# Anomaly Explanation — Complete Execution Guide

> This guide maps exactly to your `anomaly_explanation.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, and **how it connects to the Anomaly Alerts dashboard**.

---

## 🧭 Big Picture: Why Explain Anomalies?

Isolation Forest detects outlier days and flags them with an anomaly code:
- "June 15 was anomalous. Score: -0.42. Ticket count: 350."

This indicates a statistical deviation but doesn't explain the cause. Claude reviews the daily breakdown (which products failed, which components broke, regional spikes) and explains the anomaly in plain English:
- "The spike on June 15 was driven by 120 SmartWash S200 motor complaints in Region South (a 250% increase over the 7-day average), indicating a manufacturing defect in March 2025 batches."

This notebook constructs the API pipeline to explain these anomaly days automatically.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/daily_anomalies.csv` | `anomaly_detection.ipynb` | ~90 daily rows with anomaly labels and scores |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | Ticket metadata (product, component, region, severity) |
| `.env` file | Manual Setup | Your `CLAUDE_API_KEY` |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
An introduction explaining that this notebook takes outlier dates identified by Isolation Forest, extracts daily ticket distributions, and queries Claude to produce natural language explanations.

---

### 💻 Cell 2 — Imports & Setup Claude Client

**What to do:**
```python
import json
import os
import sys
import pandas as pd

sys.path.insert(0, ".")

# Load project's Claude client (supports caching in DuckDB + budget safety limits)
try:
    from src.ai.claude_client import call_claude
    print("✅ Using project Claude client (caching + budget cap enabled)")
except ImportError:
    from anthropic import Anthropic
    from dotenv import load_dotenv
    load_dotenv()
    
    client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))
    
    def call_claude(prompt, system="", max_tokens=400):
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=max_tokens,
            system=system,
            system_role="You are a product quality anomaly analyst.",
            messages=[{"role": "user", "content": prompt}],
        )
        class Result:
            text = response.content[0].text
        return Result()
    print("✅ Using direct Anthropic API client")
```

---

### 📘 Cell 3 — Prompt Engineering for Anomalies Markdown

**What to write:**
Explain that the prompt relies on comparative metrics:
- **Baseline Daily Count**: Average tickets per day on normal days.
- **Percentage Deviation**: How much higher today is compared to normal.
- **Outlier Breakdown**: Product, component, severity, and regional distributions for this specific day.

Providing normal baselines prevents Claude from hallucinating normal variations as defects.

---

### 💻 Cell 4 — Build Anomaly Prompt Function

**What to do:**
```python
def build_anomaly_prompt(anomaly_date, day_stats: dict, 
                          normal_avg: float, top_products: dict,
                          top_components: dict, severity_dist: dict,
                          region_dist: dict) -> str:
    """
    Build a comparison prompt for explaining one anomaly day.
    """
    pct_increase = ((day_stats["ticket_count"] - normal_avg) / normal_avg * 100)
    
    prompt = f"""You are a quality intelligence analyst explaining an anomaly alert to a product manager.

## ANOMALY DETAILS
- **Date**: {anomaly_date}
- **Ticket Count**: {day_stats['ticket_count']:.0f} (normal daily average: {normal_avg:.0f})
- **% Above Normal**: {pct_increase:+.0f}%
- **Anomaly Score**: {day_stats['anomaly_score']:.3f} (more negative = more anomalous)
- **Average Severity**: {day_stats['avg_severity']:.2f} (scale: 0=Low, 1=Medium, 2=Critical)
- **Critical Tickets**: {day_stats['critical_count']:.0f}

## BREAKDOWN FOR THIS DAY
- **Top Products**: {top_products}
- **Top Components**: {top_components}
- **Severity**: {severity_dist}
- **Regions**: {region_dist}

## INSTRUCTIONS
Write a 3-4 sentence explanation covering:
1. **What happened**: Describe the spike in specific terms (which product, how much above normal)
2. **Likely cause**: Based on the product/component concentration, hypothesize what caused it
3. **Severity assessment**: Is this a safety concern, quality issue, or customer inconvenience?
4. **Pattern type**: Is this likely a batch defect, seasonal pattern, or isolated incident?

Be data-driven — reference the actual numbers. Write for a non-technical product manager."""

    return prompt

print("✅ build_anomaly_prompt() defined")
```

---

### 📘 Cell 5 — Explanation Execution Markdown

**What to write:**
Explain that we load our datasets, isolate dates flagged with `anomaly_label == -1`, calculate baseline statistics dynamically, and call Claude to construct the explanations.

---

### 💻 Cell 6 — Explain Anomaly Function

**What to do:**
```python
def explain_anomaly(anomaly_date, daily_df: pd.DataFrame, 
                     ticket_df: pd.DataFrame) -> str:
    """
    Generate Claude explanation for one anomaly day.
    """
    # Get stats for this day
    day_row = daily_df[daily_df["date"] == anomaly_date].iloc[0]
    day_stats = day_row.to_dict()
    
    # Calculate baseline average from normal days (label == 1)
    normal_days = daily_df[daily_df["anomaly_label"] == 1]
    normal_avg = normal_days["ticket_count"].mean()
    
    # Isolate ticket distributions for this day
    day_tickets = ticket_df[ticket_df["date"] == anomaly_date]
    
    top_products = {str(k): int(v) for k, v in 
                    day_tickets["product_name"].value_counts().head(3).items()}
    top_components = {str(k): int(v) for k, v in 
                      day_tickets["component"].value_counts().head(3).items()}
    severity_dist = {str(k): int(v) for k, v in 
                     day_tickets["severity"].value_counts().items()}
    region_dist = {str(k): int(v) for k, v in 
                   day_tickets["region"].value_counts().items()}
    
    prompt = build_anomaly_prompt(
        anomaly_date=str(anomaly_date.date()) if hasattr(anomaly_date, 'date') else str(anomaly_date),
        day_stats=day_stats,
        normal_avg=normal_avg,
        top_products=top_products,
        top_components=top_components,
        severity_dist=severity_dist,
        region_dist=region_dist,
    )
    
    result = call_claude(
        prompt=prompt,
        system="You are a product quality anomaly analyst. Be concise and data-driven.",
        max_tokens=400,
    )
    
    return result.text

print("✅ explain_anomaly() defined")
```

---

### 💻 Cell 7 — Batch Process and Save

**What to do:**
```python
# Load data
daily = pd.read_csv("data/processed/daily_anomalies.csv")
daily["date"] = pd.to_datetime(daily["date"])

tickets = pd.read_csv("data/processed/clustered_tickets.csv")
tickets["date"] = pd.to_datetime(tickets["date"])

# Focus on top 5 most anomalous days (lowest anomaly scores)
anomaly_days = daily[daily["anomaly_label"] == -1].sort_values("anomaly_score").head(5)

explanations = {}
for _, row in anomaly_days.iterrows():
    date_str = str(row["date"].date())
    print(f"  Explaining {date_str} (score: {row['anomaly_score']:.3f})...")
    
    try:
        explanation = explain_anomaly(row["date"], daily, tickets)
        explanations[date_str] = explanation
        print(f"  ✅ Done")
    except Exception as e:
        print(f"  ❌ Error: {e}")
        explanations[date_str] = f"Error: {e}"

# Save results
output_path = "data/processed/anomaly_explanations.json"
os.makedirs("data/processed", exist_ok=True)
with open(output_path, "w") as f:
    json.dump(explanations, f, indent=2)

print(f"\n✅ Saved {len(explanations)} explanations to {output_path}")
```

---

### 📘 Cell 8 — Summary Markdown

**What to write:**
A final summary table of output mappings:

| Output File | Key Content | Used by Dashboard |
|---|---|---|
| `anomaly_explanations.json` | Date-to-Text explanation mappings | Anomaly Alerts timeline tooltip |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Missing baseline averages | Claude has no way of assessing the scale of the anomaly (e.g. +200%) | Always calculate and provide `normal_avg` |
| Overloading prompts with raw tickets | Passing 350 full ticket strings overflows context windows and spikes cost | Pass aggregated dictionaries representing distributions |
| Vague instructions | Claude writes generic observations rather than connecting component failures to batch errors | Prompt Claude to specify if it is a batch defect or isolated incident |
