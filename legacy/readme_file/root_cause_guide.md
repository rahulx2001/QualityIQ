# Root Cause Hypothesis (Production) — Complete Guide

> This is Claude's most powerful use case. Instead of just describing WHAT is happening, Claude hypothesizes **WHY** it's happening and recommends WHAT TO DO.

---

## 🧭 Summary → Root Cause: What's the Difference?

| Cluster Summary | Root Cause Hypothesis |
|---|---|
| "234 washing machine complaints about motor noise during spin cycle" | "The motor bearing in SmartWash S200 units manufactured after March 2025 appears to have a tolerance issue, causing drum wobble at high RPM. This correlates with Region South complaints, suggesting the Pune assembly line's bearing press may need recalibration." |

**Summary = the WHAT. Root Cause = the WHY + WHAT TO DO.**

---

## 📂 What You Need

| File | Created By | Contains |
|---|---|---|
| `data/processed/cluster_metadata.json` | `clustering.ipynb` | Cluster stats |
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | Tickets with cluster labels |

---

## Step 1: Create the Root Cause Module

**Create file:** `src/ai/root_cause_analyzer.py`

```python
"""
Root Cause Hypothesis Generator using Claude.
Analyzes complaint clusters and hypothesizes manufacturing/design root causes.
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

    def call_claude(prompt, system="", max_tokens=500):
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

## Step 2: The Root Cause Prompt (The Most Complex Prompt)

```python
def build_root_cause_prompt(cluster_id: int, metadata: dict, 
                             sample_tickets: list[str],
                             region_dist: dict, date_range: str) -> str:
    """
    Build a structured root-cause analysis prompt.
    
    This prompt uses CHAIN-OF-THOUGHT prompting — asking Claude to reason
    step-by-step before giving its conclusion. This produces much better analysis.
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
```

**Why this prompt structure works (prompt engineering deep dive):**

| Technique | Where Used | Why It Works |
|---|---|---|
| **Persona assignment** | "senior manufacturing quality engineer with 15 years" | Claude adopts domain expertise, uses manufacturing terminology correctly |
| **Structured context** | Cluster data section with labeled fields | Claude can reference specific numbers instead of guessing |
| **Evidence grounding** | Sample complaints | Claude reads actual customer language, catches nuances keywords miss |
| **Chain-of-thought** | "Think step-by-step" with 3 explicit steps | Forces Claude to reason before concluding, produces deeper analysis |
| **Structured output** | "Provide in this exact format" | Predictable output that your dashboard can parse reliably |

**Why 3 separate steps before the output?**
Without step-by-step: Claude jumps to a conclusion based on keywords alone.
With step-by-step: Claude first identifies the pattern, then narrows to the component, THEN hypothesizes the root cause. Each step builds on the previous — like a real engineer's investigation process.

---

## Step 3: The Root Cause Function

```python
def generate_root_cause(cluster_id: int, metadata: dict, df: pd.DataFrame, 
                         n_samples: int = 5) -> dict:
    """
    Generate a root cause hypothesis for one cluster.
    
    Returns:
        dict with 'analysis' (full text) and 'metadata' (parsed fields)
    """
    cluster_tickets = df[df["cluster"] == cluster_id]
    
    # Sample tickets
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)),
        random_state=42
    ).tolist()
    
    # Geographic context
    region_dist = cluster_tickets["region"].value_counts().to_dict()
    region_dist = {str(k): int(v) for k, v in region_dist.items()}
    
    # Date range
    date_range = f"{cluster_tickets['date'].min()} to {cluster_tickets['date'].max()}"
    
    # Build prompt
    prompt = build_root_cause_prompt(cluster_id, metadata, samples, region_dist, date_range)
    
    # Call Claude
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


def analyze_all_clusters(metadata_path: str, tickets_path: str, top_n: int = 10) -> list:
    """
    Generate root cause analysis for all clusters (or top N by size).
    """
    with open(metadata_path, "r") as f:
        all_metadata = json.load(f)
    df = pd.read_csv(tickets_path)
    
    # Sort by ticket count (analyze biggest clusters first)
    sorted_meta = sorted(all_metadata, key=lambda m: m["ticket_count"], reverse=True)[:top_n]
    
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
    
    # Save
    output_path = "data/processed/root_causes.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n✅ Saved {len(results)} root cause analyses to {output_path}")
    
    return results
```

---

## Step 4: Understanding the Output

Claude's response will look like:

```
**Pattern**: SmartWash S200 owners are consistently reporting metallic grinding 
and rattling sounds from the drum motor during spin cycles, typically appearing 
3-6 months after purchase.

**Probable Root Cause**: The drum motor bearing in SmartWash S200 units appears 
to have insufficient lubrication or an undersized bearing race, leading to 
premature wear under high-RPM spin cycle loads. The concentration in Region 
South (45% of complaints) suggests a batch-specific issue from the Pune 
manufacturing facility.

**Confidence**: Medium — The symptom pattern is highly consistent (90%+ mention 
noise during spin), but confirming the specific bearing failure mode requires 
physical inspection of returned units.

**Evidence**:
- 234 complaints with identical symptom pattern (motor noise during spin)
- Concentrated in post-March 2025 units (date range correlation)
- Region South dominance (45%) aligns with Pune assembly line output

**Recommended Actions**:
1. **Immediate**: Pull 5 returned SmartWash S200 units from Region South 
   for teardown analysis — inspect motor bearing for wear patterns
2. **Short-term**: Contact bearing supplier for batch traceability — 
   check if material spec changed in Q1 2025
3. **Long-term**: Increase motor bearing durability spec by 20% for 
   next production run; add spin-cycle vibration test to QC checklist
```

---

## How Root Causes Feed Into the Dashboard

| Output Field | Dashboard Display |
|---|---|
| Pattern | Summary card in the "RCA" tab |
| Probable Root Cause | Highlighted box with engineering details |
| Confidence | Color-coded badge (High=green, Medium=yellow, Low=red) |
| Evidence | Bullet list below the hypothesis |
| Recommended Actions | Action items with severity icons |

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not including region distribution | Claude misses geographic batch patterns | Always include regional breakdown |
| Not including date range | Claude can't identify temporal correlations | Always include date range |
| Asking "What's wrong?" (too vague) | Generic, useless response | Structure the prompt with explicit reasoning steps |
| Not requesting confidence level | Claude sounds certain about everything | Always ask for confidence + justification |
| Not requesting specific actions | Claude says "investigate further" (useless) | Request 3 time-bound actions (immediate/short/long) |
