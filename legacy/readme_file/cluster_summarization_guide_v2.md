# Cluster Summarization — Complete Execution Guide

> This guide maps exactly to your `cluster_summarization.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, and **how it feeds into the Issue Clusters dashboard**.

---

## 🧭 Big Picture: Why Summarize Clusters with Claude?

DBSCAN groups complaints into numerical piles like:
- "Cluster 3 has 234 tickets. Keywords: motor, noise, drum, spin, rattle."

This is raw data, not insights. Product managers and engineers need a human-readable description:
- "This cluster represents washing machine motor bearing failures during the spin cycle, affecting the SmartWash S200. Most complaints report a rattling sound, suggesting a non-safety physical defect."

This notebook implements the **prompt engineering** and **batch execution** loop to automatically generate these summaries.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/cluster_metadata.json` | `clustering.ipynb` | Statistical profiles of all DBSCAN clusters |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | 10K tickets with the added `cluster` column |
| `.env` file | Manual Setup | Your `CLAUDE_API_KEY` |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
An introduction explaining that this notebook converts DBSCAN clustering statistics and ticket samples into human-readable summaries using Claude.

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
    
    def call_claude(prompt, system="", max_tokens=300):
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

**Why inserts `sys.path`?**
Jupyter running inside subdirectories doesn't see root packages. Inserting `.` or root folders to `sys.path` allows you to load modules like `src.ai.claude_client` directly from the parent workspace.

---

### 📘 Cell 3 — Prompt Engineering for Summarization Markdown

**What to write:**
Explain that the prompt contains three logical sections:
1. **Context**: Group stats (ticket counts, product models, region percentages) so Claude is grounded in real statistics.
2. **Evidence**: Actual customer descriptions (truncated to 200 chars to save token cost).
3. **Instructions**: Guidelines on constraints, tone, and length.

---

### 💻 Cell 4 — Build Prompt Function

**What to do:**
```python
def build_summary_prompt(cluster_id: int, metadata: dict, sample_tickets: list[str]) -> str:
    """
    Build a structured context + evidence prompt for Claude.
    """
    prompt = f"""You are a product quality intelligence analyst for a consumer electronics company.

## CONTEXT
A clustering algorithm (DBSCAN) automatically grouped similar customer complaints together.
Here are the statistics for Cluster {cluster_id}:

- **Ticket Count**: {metadata['ticket_count']}
- **Top Keywords (from TF-IDF)**: {', '.join(metadata['top_keywords'][:8])}
- **Most Common Product**: {metadata['top_product']}
- **Most Common Component**: {metadata['top_component']}
- **Severity Distribution**: {metadata['severity_distribution']}
- **Top Regions**: {metadata.get('top_regions', 'N/A')}

## EVIDENCE
Here are {len(sample_tickets)} randomly sampled customer complaints from this cluster:
{chr(10).join(f'{i+1}. "{ticket[:200]}"' for i, ticket in enumerate(sample_tickets))}

## INSTRUCTIONS
Write a concise summary (3-4 sentences) covering:
1. **Core Issue**: What specific product defect or complaint pattern does this cluster represent?
2. **Affected Product/Component**: Which product and component are primarily affected?
3. **Severity Assessment**: Based on the severity distribution, how urgent is this?
4. **Scale**: How many customers are affected, and in which regions?

Be specific and technical. Reference the actual product and component names.
Do NOT use phrases like "the data shows" or "according to the analysis." Write directly."""

    return prompt

print("✅ build_summary_prompt() defined")
```

**Why use `chr(10)`?**
Backslashes inside f-string expressions are syntax errors in many Python versions. `chr(10)` represents the newline character dynamically.

---

### 📘 Cell 5 — Summarization Execution Markdown

**What to write:**
Explain that we load our dataset, pull sample ticket descriptions for each cluster, run Claude completions, and save the output as a JSON mapping (`cluster_id` → `summary`).

---

### 💻 Cell 6 — Summarization Function

**What to do:**
```python
def summarize_cluster(cluster_id: int, metadata: dict, df: pd.DataFrame, n_samples: int = 5) -> str:
    """
    Generate a Claude-powered summary for one cluster.
    """
    cluster_tickets = df[df["cluster"] == cluster_id]
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)),
        random_state=42
    ).tolist()
    
    prompt = build_summary_prompt(cluster_id, metadata, samples)
    
    result = call_claude(
        prompt=prompt,
        system="You are a product quality intelligence analyst. Write concise, data-grounded summaries.",
        max_tokens=300,
    )
    
    return result.text

print("✅ summarize_cluster() defined")
```

---

### 💻 Cell 7 — Batch Generate and Save

**What to do:**
```python
# Load data
with open("data/processed/cluster_metadata.json", "r") as f:
    all_metadata = json.load(f)
df = pd.read_csv("data/processed/clustered_tickets.csv")

summaries = {}
for meta in all_metadata:
    cid = meta["cluster_id"]
    print(f"  Summarizing Cluster {cid} ({meta['ticket_count']} tickets)...")
    
    try:
        summary = summarize_cluster(cid, meta, df)
        summaries[str(cid)] = summary
        print(f"  ✅ Done ({len(summary)} chars)")
    except Exception as e:
        print(f"  ❌ Error: {e}")
        summaries[str(cid)] = f"Error generating summary: {e}"

# Save results
output_path = "data/processed/cluster_summaries.json"
os.makedirs("data/processed", exist_ok=True)
with open(output_path, "w") as f:
    json.dump(summaries, f, indent=2)

print(f"\n✅ Saved {len(summaries)} summaries to {output_path}")
```

**Why handle exceptions inside the loop?**
If Claude fails or gets rate-limited on the 8th cluster, wrapping the call in `try/except` ensures we don't discard the previous 7 successful completions.

---

### 📘 Cell 8 — Summary Markdown

**What to write:**
A final summary highlighting how the output file `cluster_summaries.json` is used by the frontend dashboard. Clicking a cluster bubble in the interactive 2D t-SNE plot will trigger a tooltip displaying these AI-generated summaries.

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| No sample texts in prompt | Claude summarizes based on high-level keywords alone, missing the physical failure details | Always sample 3-5 raw descriptions |
| Massive descriptions | Passing whole, long-form tickets hits token limits and costs more | Truncate ticket descriptions (`ticket[:200]`) |
| No exception catches | A single timeout crashes the whole batch execution | Wrap each api call in a try-except block |
