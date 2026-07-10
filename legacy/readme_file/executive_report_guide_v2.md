# Executive Report Generation — Complete Execution Guide

> This guide maps exactly to your `executive_report.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, and **how it feeds into the Executive Report dashboard tab**.

---

## 🧭 Big Picture: Why Generate Executive Reports?

Your quality pipeline produces:
- 10 cluster summaries
- 5 root cause analyses
- 9 anomaly explanations
- Feature importance rankings

No VP of Quality or leadership team has time to review all these individual assets. The **Executive Report** combines all metrics, top issues, and anomalies into a single, high-impact narrative that leadership can read in 2 minutes.

---

## 📂 What You Need Before Starting

All previous pipeline stages must be complete:

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/cluster_summaries.json` | `cluster_summarization.ipynb` | AI summaries per cluster |
| `data/processed/root_causes.json` | `root_cause_analysis.ipynb` | Root cause hypotheses |
| `data/processed/anomaly_explanations.json` | `anomaly_explanation.ipynb` | Anomaly day explanations |
| `data/processed/daily_anomalies.csv` | `anomaly_detection.ipynb` | Daily ticket counts |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | Ticket descriptions + cluster IDs |
| `.env` file | Manual Setup | Your `CLAUDE_API_KEY` |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
A markdown cell explaining that this notebook aggregates all previously generated metrics, summaries, and root cause hypotheses into a single VP-level executive summary using Claude.

---

### 💻 Cell 2 — Imports & Setup Claude Client

**What to do:**
```python
import json
import os
import sys
import pandas as pd
from datetime import datetime, timedelta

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
    print("✅ Using direct Anthropic API client")
```

---

### 📘 Cell 3 — Pipeline Context Aggregation Markdown

**What to write:**
Explain that we load outputs from all previous notebook stages into a single python dictionary. Consolidating this data first helps us stay within token limits and clean up data before prompting.

---

### 💻 Cell 4 — Gather Report Context Function

**What to do:**
```python
def gather_report_context() -> dict:
    """
    Load ALL pipeline outputs into a single context dictionary.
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
    except FileNotFoundError:
        context["num_clusters"] = 0
    
    return context

print("✅ gather_report_context() defined")
```

---

### 📘 Cell 5 — Prompt Engineering (VP Persona & Constraints) Markdown

**What to write:**
Explain that the prompt structures our gathered JSON summaries and defines six exact sections for the generated document:
1. EXECUTIVE SUMMARY
2. KEY METRICS
3. TOP 3 ISSUES (Ranked by Impact)
4. ANOMALY ALERTS
5. RECOMMENDED EXECUTIVE ACTIONS
6. RISK ASSESSMENT (LOW/MEDIUM/HIGH)

---

### 💻 Cell 6 — Build Report Prompt Function

**What to do:**
```python
def build_report_prompt(context: dict) -> str:
    """
    Build the weekly executive report prompt.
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

print("✅ build_report_prompt() defined")
```

---

### 📘 Cell 7 — Report Generation Execution Markdown

**What to write:**
Explain that we pull our context, build the f-string prompt, query Claude with a higher limit (`max_tokens=800` for longer paragraphs), and write the result into `executive_report.json`.

---

### 💻 Cell 8 — Generate and Save Report

**What to do:**
```python
# Gather pipeline data
context = gather_report_context()

print("🧠 Generating executive report with Claude...")
prompt = build_report_prompt(context)

result = call_claude(
    prompt=prompt,
    system="You are a senior quality intelligence advisor. Write professional, actionable executive reports.",
    max_tokens=800,
)

report_data = {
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
os.makedirs("data/processed", exist_ok=True)
with open(output_path, "w") as f:
    json.dump(report_data, f, indent=2)

print(f"✅ Report saved to {output_path}")
```

---

### 💻 Cell 9 — Display Generated Report

**What to do:**
```python
print("="*60)
print(report_data["report"])
print("="*60)
```

---

### 📘 Cell 10 — Dashboard & Cron Summary Markdown

**What to write:**
A final summary showing how the dashboard parses `executive_report.json` to draw highlight cards and download buttons, and how a cron job can automate this weekly:
```bash
0 8 * * 1 cd /path/to/project && .venv/bin/python3 -m src.ai.report_generator
```

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Unchecked prompt lengths | Feeding all 12 clusters in full overflows limits and increases cost | Truncate text context and limit lists to the top 5 clusters |
| Vague recommendations | Claude prints "resolve issues" instead of assigning a task owner and timeline | Enforce Owner + Timeline constraints in instructions |
| Missing previous stages | Report outputs show empty strings or fail to load | Ensure all cluster, root cause, and anomaly JSON files are in `data/processed/` before running |
