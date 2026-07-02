# Cluster Summarization (Production) — Complete Guide

> After DBSCAN groups 10,000 complaints into clusters, **Claude writes human-readable summaries** so a product manager can instantly understand: "What is this cluster about? How bad is it?"

---

## 🧭 What Is Cluster Summarization?

| Without Summarization | With Summarization |
|---|---|
| "Cluster 3: 234 tickets, keywords: motor, noise, drum, spin, rattle" | "This cluster represents washing machine motor bearing failures during the spin cycle, affecting the SmartWash S200. 73% of tickets are Medium severity, suggesting a non-safety manufacturing defect that impacts customer satisfaction but not safety." |

The first is data. The second is **insight**. Claude bridges the gap.

---

## 📂 What You Need

| File | Created By | Contains |
|---|---|---|
| `data/processed/cluster_metadata.json` | `clustering.ipynb` | Keywords, top product, component, severity per cluster |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | 10K tickets with `cluster` column |

---

## Step 1: Create the Summarization Module

**Create file:** `src/ai/cluster_summarizer.py`

```python
"""
Cluster Summarization using Claude.
Generates human-readable summaries for each complaint cluster.
"""
import json
import os
import pandas as pd
from typing import Optional

# Try project client first (has caching)
try:
    from src.ai.claude_client import call_claude
    USE_PROJECT_CLIENT = True
except ImportError:
    from anthropic import Anthropic
    from dotenv import load_dotenv
    load_dotenv()
    client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))
    USE_PROJECT_CLIENT = False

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
```

---

## Step 2: Build the Prompt (This Is the Core Skill)

```python
def build_summary_prompt(cluster_id: int, metadata: dict, sample_tickets: list[str]) -> str:
    """
    Build a rich, structured prompt for Claude.
    
    The prompt has 3 sections:
    1. CONTEXT — statistical facts about the cluster
    2. EVIDENCE — actual customer complaint texts
    3. INSTRUCTIONS — exactly what output format we want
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
```

**Why each section matters:**

| Section | Purpose | Without It |
|---|---|---|
| **CONTEXT** | Gives Claude statistical facts to ground its summary | Claude invents numbers or gives vague summaries |
| **EVIDENCE** | Claude reads real customer language → understands the actual problem | Claude describes the keywords but misses the real pain point |
| **INSTRUCTIONS** | Forces structured, specific output | Claude writes a rambling essay instead of a focused summary |

**Why `chr(10)` for newlines?** Inside f-strings, backslash sequences like `\n` can cause syntax issues. `chr(10)` is the ASCII code for newline — always works.

**Why `ticket[:200]`?** Truncates long tickets to 200 characters. You're sending 5 samples — total prompt stays under 2000 characters for efficiency.

---

## Step 3: The Summarization Function

```python
def summarize_cluster(cluster_id: int, metadata: dict, df: pd.DataFrame, n_samples: int = 5) -> str:
    """
    Generate a Claude-powered summary for one cluster.
    
    Args:
        cluster_id: The DBSCAN cluster label
        metadata: dict from cluster_metadata.json
        df: Full ticket dataframe with 'cluster' column
        n_samples: Number of sample tickets to include in prompt
    
    Returns:
        str: Human-readable summary (3-4 sentences)
    """
    # Get random sample tickets from this cluster
    cluster_tickets = df[df["cluster"] == cluster_id]
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)),
        random_state=42
    ).tolist()
    
    # Build prompt
    prompt = build_summary_prompt(cluster_id, metadata, samples)
    
    # Call Claude
    result = call_claude(
        prompt=prompt,
        system="You are a product quality intelligence analyst. Write concise, data-grounded summaries.",
        max_tokens=300,
    )
    
    return result.text


def summarize_all_clusters(metadata_path: str, tickets_path: str) -> dict:
    """
    Summarize ALL clusters and save results.
    
    Returns:
        dict: {cluster_id: summary_text}
    """
    # Load data
    with open(metadata_path, "r") as f:
        all_metadata = json.load(f)
    df = pd.read_csv(tickets_path)
    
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
    with open(output_path, "w") as f:
        json.dump(summaries, f, indent=2)
    
    print(f"\n✅ Saved {len(summaries)} summaries to {output_path}")
    return summaries
```

**Why `try/except` per cluster?** If Claude fails on one cluster (rate limit, timeout), we save the others and continue. Without this, one failure kills the entire batch.

---

## Step 4: How the Dashboard Uses Summaries

The saved `cluster_summaries.json` looks like:
```json
{
  "0": "This cluster represents refrigerator compressor failures...",
  "1": "Washing machine motor bearing issues during spin cycle...",
  "2": "Smart TV screen flickering complaints concentrated in..."
}
```

Your dashboard loads this JSON and shows:
- When user clicks a cluster in the t-SNE scatter plot → summary appears
- In the "Issue Clusters" tab → table with cluster ID, size, and AI summary
- In the executive report → summaries are concatenated into a narrative

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not including sample tickets in prompt | Claude summarizes keywords, not the actual issue | Always include 3-5 real ticket descriptions |
| No error handling per cluster | One API failure kills entire batch | Wrap each call in try/except |
| Not grounding with statistics | Claude hallucinated numbers | Always include ticket_count and severity_distribution in prompt |
| Prompt too long (>5000 chars) | Higher cost, potentially truncated | Limit to 5 samples, 200 chars each |
