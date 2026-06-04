# Anomaly Explanation (Production) — Complete Guide

> Isolation Forest detected abnormal days. Claude explains **WHY** they were abnormal in plain English.

---

## 🧭 What Is Anomaly Explanation?

| Without Explanation | With Explanation |
|---|---|
| "June 15 was anomalous. Score: -0.42. Tickets: 350." | "The spike on June 15 was driven by 120 SmartWash S200 motor complaints from Region South — a 250% increase over the 7-day average. This correlates with a known bearing defect in March 2025 production batches. 65% of spike tickets were Medium severity, indicating widespread but non-safety-critical failures." |

The Isolation Forest tells you WHICH days. Claude tells you WHY.

---

## 📂 What You Need

| File | Created By | Contains |
|---|---|---|
| `data/processed/daily_anomalies.csv` | `anomaly_detection.ipynb` | ~90 daily rows with anomaly labels + scores |
| `data/processed/tickets_cleaned.csv` or `clustered_tickets.csv` | Previous notebooks | Individual ticket data for drill-down |

---

## Step 1: Create the Anomaly Explanation Module

**Create file:** `src/ai/anomaly_explainer.py`

```python
"""
Anomaly Explanation using Claude.
Takes Isolation Forest results and generates human-readable explanations.
"""
import json
import os
import pandas as pd
from typing import Optional

try:
    from src.ai.claude_client import call_claude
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
            messages=[{"role": "user", "content": prompt}],
        )
        class Result:
            text = response.content[0].text
        return Result()
```

---

## Step 2: Build the Anomaly Explanation Prompt

```python
def build_anomaly_prompt(anomaly_date, day_stats: dict, 
                          normal_avg: float, top_products: dict,
                          top_components: dict, severity_dist: dict,
                          region_dist: dict) -> str:
    """
    Build a context-rich prompt for explaining one anomaly day.
    
    Key principle: Give Claude the COMPARISON data (anomaly vs normal)
    so it can describe the deviation, not just the absolute numbers.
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

## BREAKDOWN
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
```

**Why include `normal_avg` and `% Above Normal`?**
"350 tickets" alone means nothing. "350 tickets — 250% above the 7-day average of 100" is immediately actionable. Claude uses this comparison to write impactful explanations.

---

## Step 3: The Explanation Function

```python
def explain_anomaly(anomaly_date, daily_df: pd.DataFrame, 
                     ticket_df: pd.DataFrame) -> str:
    """
    Generate Claude explanation for one anomaly day.
    
    Args:
        anomaly_date: The date that was flagged as anomalous
        daily_df: DataFrame from daily_anomalies.csv
        ticket_df: DataFrame with individual tickets
    
    Returns:
        str: Human-readable explanation
    """
    # Get this day's aggregate stats
    day_row = daily_df[daily_df["date"] == anomaly_date].iloc[0]
    day_stats = day_row.to_dict()
    
    # Normal average (excluding anomaly days)
    normal_days = daily_df[daily_df["anomaly_label"] == 1]
    normal_avg = normal_days["ticket_count"].mean()
    
    # Get individual tickets for this day (for breakdown)
    day_tickets = ticket_df[ticket_df["date"] == anomaly_date]
    
    top_products = {str(k): int(v) for k, v in 
                    day_tickets["product_name"].value_counts().head(3).items()}
    top_components = {str(k): int(v) for k, v in 
                      day_tickets["component"].value_counts().head(3).items()}
    severity_dist = {str(k): int(v) for k, v in 
                     day_tickets["severity"].value_counts().items()}
    region_dist = {str(k): int(v) for k, v in 
                   day_tickets["region"].value_counts().items()}
    
    # Build prompt
    prompt = build_anomaly_prompt(
        anomaly_date=str(anomaly_date.date()) if hasattr(anomaly_date, 'date') else str(anomaly_date),
        day_stats=day_stats,
        normal_avg=normal_avg,
        top_products=top_products,
        top_components=top_components,
        severity_dist=severity_dist,
        region_dist=region_dist,
    )
    
    # Call Claude
    result = call_claude(
        prompt=prompt,
        system="You are a product quality anomaly analyst. Be concise and data-driven.",
        max_tokens=400,
    )
    
    return result.text


def explain_all_anomalies(daily_path: str, tickets_path: str, top_n: int = 10) -> dict:
    """
    Explain all anomaly days (or top N by severity).
    """
    daily = pd.read_csv(daily_path)
    daily["date"] = pd.to_datetime(daily["date"])
    
    tickets = pd.read_csv(tickets_path)
    tickets["date"] = pd.to_datetime(tickets["date"])
    
    # Get anomaly days, sorted by score (most anomalous first)
    anomaly_days = daily[daily["anomaly_label"] == -1].sort_values("anomaly_score").head(top_n)
    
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
    
    # Save
    output_path = "data/processed/anomaly_explanations.json"
    with open(output_path, "w") as f:
        json.dump(explanations, f, indent=2)
    print(f"\n✅ Saved {len(explanations)} explanations to {output_path}")
    
    return explanations
```

---

## Step 4: How the Dashboard Uses Explanations

The `anomaly_explanations.json` maps dates to explanations:
```json
{
  "2025-06-15": "The spike on June 15...",
  "2025-07-02": "A significant increase in..."
}
```

**Dashboard display:**
- **Anomaly timeline chart** → red dots on anomaly days
- **Click a red dot** → tooltip shows Claude's explanation
- **Anomaly Alerts tab** → sorted list of anomaly days with explanations and severity badges

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not providing the normal average | Claude can't assess HOW abnormal the day was | Always include baseline comparison |
| Not breaking down by product/component | Explanation is generic: "tickets increased" | Always include top products and components |
| Sending all 350 individual tickets in prompt | Prompt is massive, expensive, and slow | Send aggregate breakdowns, not raw tickets |
| Not asking about pattern type | Claude doesn't distinguish batch defect from seasonal | Explicitly ask: batch defect, seasonal, or isolated? |
