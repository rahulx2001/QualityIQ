# Executive Report Generation — Complete Guide

> Claude generates a **weekly/monthly executive summary** combining ALL pipeline insights into one document a VP of Quality can read in 2 minutes.

---

## 🧭 Why an Executive Report?

Your pipeline produces:
- 10 cluster summaries
- 5 root cause analyses
- 9 anomaly explanations
- Feature importance ranking
- Severity model accuracy

No VP will read all of that. The **executive report** combines everything into a single 1-page narrative with key metrics, top issues, and recommended actions.

### What the Report Looks Like

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY INTELLIGENCE WEEKLY REPORT
Period: June 9–15, 2025
Generated: 2025-06-16 08:00 AM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KEY METRICS
• Total Tickets: 782 (↑12% vs last week)
• Critical Tickets: 47 (↓8% vs last week)
• Top Issue: SmartWash S200 motor noise (Cluster 3, 234 tickets)
• Anomaly Days: 2 (June 12, June 15)
• Model Accuracy: 82.3% on severity prediction

TOP 3 ISSUES
1. SmartWash S200 Motor Bearing — 234 tickets, Medium severity
   Root Cause: Bearing lubrication spec too low for high-RPM spin
   Action: Pull 5 returned units for teardown analysis

2. CoolBreeze C300 Compressor — 187 tickets, 35% Critical
   Root Cause: Compressor relay overheating in ambient >40°C
   Action: Redesign relay thermal protection circuit

3. SmartTV UltraView — 142 tickets, Low severity
   Root Cause: Firmware v2.3 causing intermittent screen flicker
   Action: Push OTA firmware patch v2.3.1

ANOMALY ALERTS
• June 12: 280 tickets (+150% above avg) — SmartWash batch
• June 15: 350 tickets (+215% above avg) — Cross-product spike

RECOMMENDED EXECUTIVE ACTIONS
1. Escalate SmartWash S200 bearing issue to Pune plant manager
2. Approve emergency firmware update for SmartTV UltraView
3. Request supplier audit for CoolBreeze compressor relay vendor
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 📂 What You Need

| File | Created By | Contains |
|---|---|---|
| `data/processed/cluster_summaries.json` | `cluster_summarizer.py` | AI summaries per cluster |
| `data/processed/root_causes.json` | `root_cause_analyzer.py` | Root cause hypotheses |
| `data/processed/anomaly_explanations.json` | `anomaly_explainer.py` | Anomaly day explanations |
| `data/processed/daily_anomalies.csv` | `anomaly_detection.ipynb` | Daily stats |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | Ticket data |

**All previous pipeline stages must be complete before this step.**

---

## Step 1: Create the Report Generator Module

**Create file:** `src/ai/report_generator.py`

```python
"""
Executive Report Generator using Claude.
Combines all pipeline outputs into a single executive summary.
"""
import json
import os
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

try:
    from src.ai.claude_client import call_claude
except ImportError:
    from anthropic import Anthropic
    from dotenv import load_dotenv
    load_dotenv()
    client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))

    def call_claude(prompt, system="", max_tokens=800):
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

## Step 2: Gather All Pipeline Data

```python
def gather_report_context() -> dict:
    """
    Load ALL pipeline outputs into a single context dictionary.
    This becomes the input for Claude's executive report prompt.
    """
    context = {}
    
    # ---- Ticket statistics ----
    df = pd.read_csv("data/processed/clustered_tickets.csv")
    df["date"] = pd.to_datetime(df["date"])
    
    context["total_tickets"] = len(df)
    context["date_range"] = f"{df['date'].min().date()} to {df['date'].max().date()}"
    context["severity_counts"] = df["severity"].value_counts().to_dict()
    context["top_products"] = df["product_name"].value_counts().head(5).to_dict()
    context["top_components"] = df["component"].value_counts().head(5).to_dict()
    context["region_counts"] = df["region"].value_counts().to_dict()
    
    # ---- Cluster summaries ----
    try:
        with open("data/processed/cluster_summaries.json", "r") as f:
            context["cluster_summaries"] = json.load(f)
    except FileNotFoundError:
        context["cluster_summaries"] = {}
    
    # ---- Root cause analyses ----
    try:
        with open("data/processed/root_causes.json", "r") as f:
            context["root_causes"] = json.load(f)
    except FileNotFoundError:
        context["root_causes"] = []
    
    # ---- Anomaly explanations ----
    try:
        with open("data/processed/anomaly_explanations.json", "r") as f:
            context["anomaly_explanations"] = json.load(f)
    except FileNotFoundError:
        context["anomaly_explanations"] = {}
    
    # ---- Anomaly statistics ----
    try:
        daily = pd.read_csv("data/processed/daily_anomalies.csv")
        daily["date"] = pd.to_datetime(daily["date"])
        anomaly_days = daily[daily["anomaly_label"] == -1]
        context["anomaly_count"] = len(anomaly_days)
        context["avg_daily_tickets"] = round(daily["ticket_count"].mean(), 1)
        context["worst_anomaly_date"] = str(anomaly_days.sort_values("anomaly_score").iloc[0]["date"].date()) if len(anomaly_days) > 0 else "None"
    except FileNotFoundError:
        context["anomaly_count"] = 0
        context["avg_daily_tickets"] = 0
    
    # ---- Cluster metadata ----
    try:
        with open("data/processed/cluster_metadata.json", "r") as f:
            clusters = json.load(f)
        context["num_clusters"] = len(clusters)
        context["largest_cluster"] = max(clusters, key=lambda c: c["ticket_count"])
    except FileNotFoundError:
        context["num_clusters"] = 0
    
    return context
```

**Why gather everything first?**
Claude has a context limit. By collecting all data first, you can control exactly how much goes into the prompt. If the context is too large, you trim the least important parts.

---

## Step 3: Build the Executive Report Prompt

```python
def build_report_prompt(context: dict) -> str:
    """
    Build the executive report prompt.
    
    This is the LONGEST and most carefully crafted prompt in the entire project.
    It must produce a professional report a VP can act on.
    """
    
    # Format cluster summaries
    cluster_text = ""
    for cid, summary in list(context.get("cluster_summaries", {}).items())[:5]:
        cluster_text += f"\n  Cluster {cid}: {summary[:200]}"
    
    # Format root causes
    rca_text = ""
    root_causes = context.get("root_causes", [])
    if isinstance(root_causes, list):
        for rca in root_causes[:3]:
            rca_text += f"\n  Cluster {rca.get('cluster_id', '?')}: {rca.get('analysis', '')[:250]}"
    elif isinstance(root_causes, dict):
        for cid, analysis in list(root_causes.items())[:3]:
            rca_text += f"\n  Cluster {cid}: {analysis[:250]}"
    
    # Format anomaly explanations
    anomaly_text = ""
    for date, explanation in list(context.get("anomaly_explanations", {}).items())[:3]:
        anomaly_text += f"\n  {date}: {explanation[:200]}"
    
    prompt = f"""You are a VP-level quality intelligence advisor generating a weekly executive report 
for a consumer electronics company's quality team.

## RAW DATA SUMMARY
- **Period**: {context['date_range']}
- **Total Customer Complaints**: {context['total_tickets']}
- **Average Daily Tickets**: {context.get('avg_daily_tickets', 'N/A')}
- **Severity Breakdown**: {context['severity_counts']}
- **Top 5 Products by Volume**: {context['top_products']}
- **Top 5 Components by Volume**: {context['top_components']}
- **Regional Distribution**: {context['region_counts']}

## AI-GENERATED CLUSTER SUMMARIES (from {context['num_clusters']} clusters)
{cluster_text if cluster_text else '  No cluster summaries available'}

## ROOT CAUSE ANALYSES
{rca_text if rca_text else '  No root cause analyses available'}

## ANOMALY DAYS ({context.get('anomaly_count', 0)} detected)
{anomaly_text if anomaly_text else '  No anomalies detected'}

## INSTRUCTIONS
Generate a professional executive report with these EXACT sections:

### EXECUTIVE SUMMARY
2-3 sentences capturing the overall quality landscape this period.

### KEY METRICS
Bullet points with the most important numbers (total tickets, critical %, 
week-over-week trend if applicable, anomaly days count).

### TOP 3 ISSUES (Ranked by Impact)
For each:
- Issue name and affected product
- Ticket count and severity
- Root cause hypothesis (if available)
- Recommended action

### ANOMALY ALERTS
Brief summary of each anomaly day with cause and impact.

### RECOMMENDED EXECUTIVE ACTIONS
3-5 prioritized action items for leadership, each with:
- Action description
- Owner (suggested team/role)
- Timeline (immediate/this week/this month)

### RISK ASSESSMENT
Overall quality risk level (LOW/MEDIUM/HIGH) with 1-sentence justification.

Write in a professional, data-driven tone. Use actual numbers from the data.
Keep the entire report under 600 words."""

    return prompt
```

**Why this is the most complex prompt:**

| Challenge | How We Handle It |
|---|---|
| Multiple data sources | `gather_report_context()` consolidates everything |
| VP audience | "professional, data-driven tone" instruction |
| Actionability | Explicit "Owner + Timeline" for each action |
| Conciseness | "under 600 words" prevents rambling |
| Structure | Exact section headers ensure consistent format |

---

## Step 4: Generate the Report

```python
def generate_executive_report() -> dict:
    """
    Generate the complete executive report.
    
    Returns:
        dict with 'report' (text), 'generated_at', and 'context_summary'
    """
    print("📊 Gathering pipeline data...")
    context = gather_report_context()
    
    print("🧠 Generating executive report with Claude...")
    prompt = build_report_prompt(context)
    
    result = call_claude(
        prompt=prompt,
        system="You are a senior quality intelligence advisor. Write professional, actionable executive reports.",
        max_tokens=800,
    )
    
    report = {
        "report": result.text,
        "generated_at": datetime.now().isoformat(),
        "period": context["date_range"],
        "total_tickets": context["total_tickets"],
        "severity_counts": context["severity_counts"],
        "anomaly_count": context.get("anomaly_count", 0),
        "num_clusters": context["num_clusters"],
    }
    
    # Save
    output_path = "data/processed/executive_report.json"
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"\n✅ Report saved to {output_path}")
    print(f"\n{'='*60}")
    print(result.text)
    print(f"{'='*60}")
    
    return report


if __name__ == "__main__":
    generate_executive_report()
```

Run it: `.venv/bin/python3 -m src.ai.report_generator`

---

## Step 5: How the Dashboard Uses the Report

The `executive_report.json` is loaded by the dashboard's "Executive Report" tab:

```json
{
  "report": "EXECUTIVE SUMMARY\n\nThis period saw 10,000 customer complaints...",
  "generated_at": "2025-06-16T08:00:00",
  "period": "2025-05-01 to 2025-07-31",
  "total_tickets": 10000,
  "severity_counts": {"Low": 3500, "Medium": 4200, "Critical": 2300},
  "anomaly_count": 9,
  "num_clusters": 12
}
```

**Dashboard display:**
- Full formatted report with section headers
- Key metrics as highlight cards at the top
- "Download as PDF" button for sharing
- "Regenerate" button to refresh the report with latest data

---

## Step 6: Scheduling Automatic Report Generation (Optional)

For weekly reports, add a cron job:

```bash
# Generate report every Monday at 8 AM
# Add to crontab: crontab -e
0 8 * * 1 cd /path/to/quality-intelligence-pipeline && .venv/bin/python3 -m src.ai.report_generator
```

Or in FastAPI, trigger it via an endpoint (see `fastapi_guide.md`).

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not running all previous stages | Report has empty sections | Ensure cluster_summaries, root_causes, anomaly_explanations all exist |
| Sending all 10 cluster summaries in full | Prompt too long → cost + truncation | Truncate to 200 chars each, top 5 only |
| Not asking for specific actions with owners | VP gets "investigate issues" — useless | Require "Owner + Timeline" format |
| Not asking for risk assessment | VP doesn't know urgency level | Always include HIGH/MEDIUM/LOW rating |
| Not saving the report JSON | Dashboard can't load it | Always save to `data/processed/` |

---

## 💰 Cost

One executive report = one Claude call with ~2000 tokens = **~$0.005**. You can generate one daily for less than $0.15/month.
