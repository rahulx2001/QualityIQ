# Root Cause Hypothesis — Complete Execution Guide

> This guide maps exactly to your `root_cause_analysis.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, and **how it feeds into the Root Cause Analysis dashboard tab**.

---

## 🧭 Big Picture: Summaries vs. Root Cause Analyses

While summaries explain WHAT is happening, Root Cause Analysis (RCA) explains **WHY** it is happening and recommends **WHAT TO DO**:

| Product Summary | Root Cause Hypothesis |
|---|---|
| "234 washing machine complaints about motor noise during spin cycle." | "The drum motor bearing in SmartWash S200 units manufactured after March 2025 has a tolerance defect, causing drum wobble at high RPM. Concentrated in Region South, suggesting the Pune assembly line's bearing press needs calibration." |

This notebook uses **Chain-of-Thought prompting** to force Claude to analyze symptom patterns, component interactions, and geographic layouts before drawing engineering hypotheses.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/cluster_metadata.json` | `clustering.ipynb` | Stats on all DBSCAN clusters |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | Ticket descriptions + cluster IDs |
| `.env` file | Manual Setup | Your `CLAUDE_API_KEY` |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
A markdown introduction explaining that this notebook runs Root Cause Analysis (RCA) on defect clusters. It leverages Chain-of-Thought prompting to produce probable root causes, confidence rankings, supporting evidence, and immediate/short/long-term corrective actions.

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
    
    def call_claude(prompt, system="", max_tokens=600):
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

### 📘 Cell 3 — Chain-of-Thought Prompting Markdown

**What to write:**
Explain the structure of the RCA prompt:
- **CLUSTER DATA**: Feeds raw numbers, products, components, severity, and regional breakdown.
- **EVIDENCE**: Real customer snippets.
- **ANALYSIS INSTRUCTIONS**: Forces Claude to think step-by-step:
  1. Pattern Identification
  2. Component Failure Mode
  3. Manufacturing/Design Cause
  4. Final Output Formatting

---

### 💻 Cell 4 — Build Prompt Function

**What to do:**
```python
def build_root_cause_prompt(cluster_id: int, metadata: dict, 
                             sample_tickets: list[str],
                             region_dist: dict, date_range: str) -> str:
    """
    Build a structured prompt leveraging Chain-of-Thought reasoning.
    """
    prompt = f"""You are a senior manufacturing quality engineer with 15 years of experience 
in consumer electronics failure analysis. You are analyzing customer complaints that were 
automatically grouped together by a machine learning clustering algorithm.

## CLUSTER DATA
- **Cluster ID**: {cluster_id}
- **Total Tickets**: {metadata['ticket_count']}
- **Date Range**: {date_range}
- **Top Keywords (from TF-IDF)**: {', '.join(metadata['top_keywords'][:10])}
- **Primary Product**: {metadata['top_product']}
- **Primary Component**: {metadata['top_component']}
- **Severity Distribution**: {metadata['severity_distribution']}
- **Geographic Distribution**: {region_dist}

## SAMPLE COMPLAINTS ({len(sample_tickets)} of {metadata['ticket_count']})
{chr(10).join(f'{i+1}. "{ticket[:250]}"' for i, ticket in enumerate(sample_tickets))}

## ANALYSIS INSTRUCTIONS

Think step-by-step:

### Step 1: Pattern Identification
What common failure pattern connects these complaints? Consider:
- Common symptoms described by customers
- Timing of failures (after purchase, during specific usage)
- Environmental or usage conditions mentioned

### Step 2: Component Analysis  
Which specific component or subsystem is most likely failing? Consider:
- The keywords and actual complaint descriptions
- Whether it's a sudden failure or gradual degradation
- Whether it affects all units or a specific batch

### Step 3: Root Cause Hypothesis
Based on Steps 1 and 2, what is the most probable manufacturing or design root cause? Consider:
- Material quality issues
- Assembly process defects
- Design specification gaps
- Supplier quality issues
- Environmental stress factors

### Step 4: Output (REQUIRED FORMAT)

Provide your analysis in this exact format:

**Pattern**: [1 sentence describing the failure pattern]

**Probable Root Cause**: [1-2 sentences with the specific manufacturing/design hypothesis]

**Confidence**: [High / Medium / Low] — [1 sentence explaining why]

**Evidence**: [2-3 bullet points of data supporting your hypothesis]

**Recommended Actions**:
1. [Immediate action — within 1 week]
2. [Short-term investigation — within 1 month]  
3. [Long-term prevention — design/process change]"""

    return prompt

print("✅ build_root_cause_prompt() defined")
```

---

### 📘 Cell 5 — Root Cause Function Explanation Markdown

**What to write:**
Explain that we write `generate_root_cause` to pull the date ranges and region distributions dynamically from the dataset, feed them into the prompt generator, run inference via Claude, and structure the response dictionary.

---

### 💻 Cell 6 — Root Cause Generation Function

**What to do:**
```python
def generate_root_cause(cluster_id: int, metadata: dict, df: pd.DataFrame, 
                         n_samples: int = 5) -> dict:
    """
    Generate a root cause hypothesis for one cluster.
    """
    cluster_tickets = df[df["cluster"] == cluster_id]
    
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)),
        random_state=42
    ).tolist()
    
    # Calculate distributions dynamically
    region_dist = cluster_tickets["region"].value_counts().to_dict()
    region_dist = {str(k): int(v) for k, v in region_dist.items()}
    date_range = f"{cluster_tickets['date'].min()} to {cluster_tickets['date'].max()}"
    
    prompt = build_root_cause_prompt(cluster_id, metadata, samples, region_dist, date_range)
    
    result = call_claude(
        prompt=prompt,
        system="You are a senior manufacturing quality engineer. Be specific, technical, and actionable.",
        max_tokens=600,
    )
    
    return {
        "cluster_id": cluster_id,
        "analysis": result.text,
        "ticket_count": metadata["ticket_count"],
        "product": metadata["top_product"],
        "component": metadata["top_component"],
    }

print("✅ generate_root_cause() defined")
```

---

### 💻 Cell 7 — Batch Process and Save

**What to do:**
```python
# Load data
with open("data/processed/cluster_metadata.json", "r") as f:
    all_metadata = json.load(f)
df = pd.read_csv("data/processed/clustered_tickets.csv")

# Focus on top 5 largest clusters first to manage API costs
sorted_meta = sorted(all_metadata, key=lambda m: m["ticket_count"], reverse=True)[:5]

results = []
for meta in sorted_meta:
    cid = meta["cluster_id"]
    print(f"  Analyzing Cluster {cid} ({meta['ticket_count']} tickets)...")
    
    try:
        rca = generate_root_cause(cid, meta, df)
        results.append(rca)
        print(f"  ✅ Done")
    except Exception as e:
        print(f"  ❌ Error: {e}")
        results.append({
            "cluster_id": cid,
            "analysis": f"Error: {e}",
            "ticket_count": meta["ticket_count"],
            "product": meta["top_product"],
            "component": meta["top_component"],
        })

# Save results
output_path = "data/processed/root_causes.json"
os.makedirs("data/processed", exist_ok=True)
with open(output_path, "w") as f:
    json.dump(results, f, indent=2)

print(f"\n✅ Saved {len(results)} root cause reports to {output_path}")
```

---

### 📘 Cell 8 — Dashboard Integration Markdown

**What to write:**
Explain that the saved file `root_causes.json` feeds directly into the frontend dashboard's "Root Cause Analysis" tab. It maps each cluster ID to its probable cause, confidence badge, supporting facts, and actionable engineering recommendations.

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Omitting date ranges | Claude cannot establish if the failures represent a manufacturing batch spike or a slow wear pattern | Pass date ranges calculated from the cluster tickets |
| Vague instructions | Claude prints generic advice like "maintain machinery" instead of product-specific bearing tolerances | Enforce Step-by-Step constraints inside the prompt |
| No confidence scoring | Users cannot distinguish speculative hypotheses from solid data-grounded conclusions | Require Claude to specify High/Medium/Low confidence and justify it |
