# Claude Integration Notebook — Complete Execution Guide

> This guide maps exactly to your `claude_integration.ipynb` notebook. Every cell is explained: **what to do**, **how to build the prompts**, **why each use case matters**, and **how the AI output connects to the dashboard**.

---

## 🧭 Big Picture: Why Claude Integration?

Your ML models found patterns:
- **DBSCAN**: "Cluster 3 has 234 tickets with keywords: motor, noise, drum, spin"
- **Isolation Forest**: "June 15 was anomalous: 350 tickets, score = -0.42"
- **XGBoost**: "has_safety_mention is the #1 severity predictor"

But a product manager or factory engineer can't act on "cluster 3" or "score -0.42." They need:
- "Cluster 3 represents washing machine motor bearing failures during the spin cycle, concentrated in units manufactured after March 2025"
- "The spike on June 15 was caused by 120 SmartWash S200 units in Region South reporting drum motor rattling — likely a batch defect from the Pune assembly line"

**Claude converts ML outputs into human-readable, actionable insights.**

### What Claude Does in This Project (3 Use Cases)

| # | Use Case | What ML Provides | What Claude Adds |
|---|---|---|---|
| 1 | **Cluster Summarization** | Keywords + stats per cluster | "This cluster is about X, affecting Y, with Z severity pattern" |
| 2 | **Root Cause Hypothesis** | Cluster tickets + metadata | "The probable root cause is X. Confidence: High. Recommended actions: ..." |
| 3 | **Anomaly Explanation** | Spike date + product/component breakdown | "The spike was caused by X, suggesting a batch defect from Y" |

### Why Not Just Write Summaries Manually?

You COULD read 234 tickets in Cluster 3 and write a summary yourself. But:
1. That takes 30+ minutes per cluster × 10 clusters = 5+ hours
2. Your summaries would be inconsistent
3. In production, new clusters form daily — you can't manually summarize forever
4. Claude does it in 3 seconds per cluster, consistently, at scale

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/clustered_tickets.csv` | `clustering.ipynb` | 10K tickets with `cluster` column |
| `data/processed/cluster_metadata.json` | `clustering.ipynb` | Keywords + stats per cluster |
| `data/processed/daily_anomalies.csv` | `anomaly_detection.ipynb` | ~90 daily rows with anomaly flags |
| `.env` file with `CLAUDE_API_KEY` | You (manual setup) | Your Anthropic API key |

### Setting Up Claude API Key

If you haven't done this yet:

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create an API key
3. Create a `.env` file in `quality-intelligence-pipeline/`:
```
CLAUDE_API_KEY=sk-ant-your-key-here
CLAUDE_MODEL=claude-sonnet-4-6
MAX_TOKENS=300
MAX_DAILY_CLAUDE_COST=1.00
```

**Cost estimation:** Each Claude call costs ~$0.001-0.003. For 10 clusters + 5 anomalies = ~15 calls = ~$0.03 total. Well within free tier.

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
Explain the three Claude use cases: Cluster Summarization, Root Cause Hypothesis, and Anomaly Explanation.

Mention that Claude is used as a **post-processing layer** — it doesn't replace ML models, it makes their outputs human-readable.

---

### 💻 Cell 2 — Setup Claude Client

**What to do:**
```python
import json
import os
import sys
import pandas as pd

sys.path.insert(0, ".")

# Try using the project's built-in Claude client (has caching + budget cap)
try:
    from src.ai.claude_client import call_claude
    print("✅ Using project Claude client (caching + budget cap)")
    PROJECT_CLIENT = True
except Exception as e:
    print(f"⚠️  Project client not available: {e}")
    print("   Using direct Anthropic API")
    PROJECT_CLIENT = False
    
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
            def __init__(self, text):
                self.text = text
        return Result(response.content[0].text)
```

**Why two options?**
Your project has a built-in Claude client (`src/ai/claude_client.py`) with:
- **Response caching** in DuckDB → same prompt = instant response, no API cost
- **Daily budget cap** ($1/day default) → prevents runaway costs
- **Sanitized logging** → API keys never appear in logs

If that client can't load (e.g., DuckDB issue), the fallback uses the raw Anthropic API directly. Either way, Claude calls work.

**What the fallback `Result` class does:**
The project client returns a `ClaudeResult` object with a `.text` attribute. The fallback wraps the raw response in a simple class with the same `.text` attribute, so the rest of the notebook code works identically with both clients.

---

### 💻 Cell 3 — Load Cluster & Anomaly Data

**What to do:**
```python
# Load cluster metadata
with open("data/processed/cluster_metadata.json", "r") as f:
    cluster_metadata = json.load(f)
print(f"✅ Loaded {len(cluster_metadata)} clusters")

# Load ticket data
df = pd.read_csv("data/processed/clustered_tickets.csv")
df["date"] = pd.to_datetime(df["date"])
print(f"✅ Loaded {len(df)} tickets")

# Load anomaly data
daily = pd.read_csv("data/processed/daily_anomalies.csv")
daily["date"] = pd.to_datetime(daily["date"])
anomaly_days = daily[daily["anomaly_label"] == -1].sort_values("anomaly_score")
print(f"✅ Loaded {len(anomaly_days)} anomaly days")
```

---

### 📘 Cell 4 — Use Case 1: Cluster Summarization Explanation Markdown

**What to write:**
Explain the goal: for each cluster, generate a 2-3 sentence summary that a product manager can read and immediately understand.

The prompt needs to give Claude enough context:
- How many tickets are in this cluster
- What keywords define it
- What product/component dominates
- What the severity breakdown looks like
- A few sample complaint texts (so Claude reads actual customer language)

**Prompt engineering principle:** Claude produces better output when given **structured context + specific instructions**. Don't just say "summarize this cluster." Say "You are a product quality engineer. Here are the cluster statistics and sample complaints. Write a 2-3 sentence summary including the core issue, affected product, and severity pattern."

---

### 💻 Cell 5 — Cluster Summarization Function

**What to do:**
```python
def summarize_cluster(cluster_id, cluster_meta, df, n_samples=5):
    """Generate a human-readable summary for a complaint cluster."""
    
    # Find this cluster's metadata
    meta = next(m for m in cluster_meta if m["cluster_id"] == cluster_id)
    
    # Get sample complaint texts from this cluster
    cluster_tickets = df[df["cluster"] == cluster_id]
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)), random_state=42
    ).tolist()
    
    # Build the prompt with rich context
    prompt = f"""You are a product quality engineer analyzing customer complaints 
that were automatically grouped together by a clustering algorithm.

**Cluster ID**: {cluster_id}
**Ticket Count**: {meta['ticket_count']}
**Top Keywords**: {', '.join(meta['top_keywords'][:10])}
**Most Common Product**: {meta['top_product']}
**Most Common Component**: {meta['top_component']}
**Severity Distribution**: {meta['severity_distribution']}

**Sample Complaints ({n_samples} of {meta['ticket_count']}):**
{chr(10).join(f'- "{desc[:200]}"' for desc in samples)}

Write a concise 2-3 sentence summary of what this complaint cluster is about.
Include: the core issue, affected product/component, and severity pattern.
Be specific and technical — avoid vague language."""

    result = call_claude(prompt, system="You are a product quality intelligence analyst.", max_tokens=300)
    return result.text
```

**Breaking down the prompt (every line matters):**

| Prompt Section | Why It's There |
|---|---|
| "You are a product quality engineer" | Sets Claude's persona — it writes like an engineer, not a generic chatbot |
| Cluster ID, Ticket Count | Context: how big and important this cluster is |
| Top Keywords | TF-IDF keywords tell Claude the statistical theme |
| Most Common Product/Component | Metadata context — Claude can reference specific product names |
| Severity Distribution | Tells Claude if this is a high-risk cluster or low-priority |
| Sample Complaints | The actual customer language — Claude reads these to understand the real issue beyond just keywords |
| "2-3 sentence summary" | Controls output length. Without this, Claude might write 500 words |
| "specific and technical" | Prevents vague output like "customers are unhappy with the product" |

**Why `chr(10)` instead of `\n`?**
Inside an f-string, `\n` can cause issues. `chr(10)` is the character code for newline — it works reliably in all Python string contexts.

**Why `desc[:200]`?**
Truncates long descriptions to 200 characters. Claude has a context limit, and we're sending 5 samples — total prompt should stay under 2000 characters for efficiency.

---

### 💻 Cell 6 — Run Cluster Summarization

**What to do:**
```python
print("🧠 Generating Cluster Summaries...\n")
cluster_summaries = {}

for meta in cluster_metadata:
    cid = meta["cluster_id"]
    print(f"  Cluster {cid} ({meta['ticket_count']} tickets)...")
    
    summary = summarize_cluster(cid, cluster_metadata, df)
    cluster_summaries[cid] = summary
    
    print(f"  → {summary[:120]}...\n")

# Save
with open("data/processed/cluster_summaries.json", "w") as f:
    json.dump({str(k): v for k, v in cluster_summaries.items()}, f, indent=2)

print(f"✅ Saved {len(cluster_summaries)} summaries to cluster_summaries.json")
```

**Expected output:**
```
Cluster 0 (342 tickets)...
  → "This cluster represents refrigerator compressor failures, primarily affecting
     the CoolBreeze C300 model. Customers report..."

Cluster 1 (289 tickets)...
  → "Washing machine drum motor noise complaints, concentrated in the SmartWash
     S200. The severity distribution is predominantly Low (65%)..."
```

**What to verify:**
- Each summary should be coherent and match the keywords
- Summaries should mention the specific product/component names
- If summaries are generic ("customers are having issues"), improve the prompt by adding "Be specific — reference product names, component names, and failure patterns"

---

### 📘 Cell 7 — Use Case 2: Root Cause Hypothesis Explanation Markdown

**What to write:**
Explain that Root Cause Hypothesis goes deeper than summarization. Instead of just describing what's happening, Claude **hypothesizes WHY** it's happening.

This is the most impressive Claude use case for interviews:
- It shows **prompt engineering** (building context-rich prompts)
- It shows **chain-of-thought reasoning** (asking Claude to think step-by-step)
- It shows **domain thinking** (framing the problem like a manufacturing engineer)

---

### 💻 Cell 8 — Root Cause Hypothesis Function

**What to do:**
```python
def generate_root_cause(cluster_id, cluster_meta, df, n_samples=5):
    """Generate a root cause hypothesis for a complaint cluster."""
    
    meta = next(m for m in cluster_meta if m["cluster_id"] == cluster_id)
    cluster_tickets = df[df["cluster"] == cluster_id]
    samples = cluster_tickets["description"].sample(
        n=min(n_samples, len(cluster_tickets)), random_state=42
    ).tolist()
    
    # Region distribution for geographic context
    region_dist = cluster_tickets["region"].value_counts().to_dict()
    date_range = f"{cluster_tickets['date'].min().date()} to {cluster_tickets['date'].max().date()}"
    
    prompt = f"""You are a manufacturing quality engineer with 15 years of experience.
Analyze these customer complaints that were automatically clustered together.

**Cluster Keywords:** {', '.join(meta['top_keywords'][:10])}
**Product:** {meta['top_product']}
**Component:** {meta['top_component']}
**Ticket Count:** {meta['ticket_count']}
**Date Range:** {date_range}
**Region Distribution:** {region_dist}
**Severity Distribution:** {meta['severity_distribution']}

**Sample Complaints ({n_samples} of {meta['ticket_count']}):**
{chr(10).join(f'- "{desc[:200]}"' for desc in samples)}

Think step-by-step:
1. What pattern connects these complaints?
2. What component/process is likely failing?
3. What could be the manufacturing root cause?

Then provide:
- **Probable Root Cause**: (1-2 sentences)
- **Confidence**: High / Medium / Low
- **Recommended Actions**: (2-3 bullet points for the engineering team)"""

    result = call_claude(
        prompt,
        system="You are a senior manufacturing quality engineer. Provide specific, actionable analysis.",
        max_tokens=500
    )
    return result.text
```

**What's different from summarization?**

| Aspect | Summarization | Root Cause Hypothesis |
|---|---|---|
| **Goal** | Describe WHAT is happening | Hypothesize WHY it's happening |
| **Persona** | "quality intelligence analyst" | "manufacturing engineer with 15 years experience" |
| **Extra context** | Basic stats | Region distribution + date range (geographic/temporal patterns) |
| **Reasoning** | Direct summary | Step-by-step chain-of-thought |
| **Output** | 2-3 sentences | Root cause + confidence + action items |
| **max_tokens** | 300 | 500 (longer output needed) |

**Why chain-of-thought prompting ("Think step-by-step")?**
When Claude thinks through a problem sequentially, it produces better analyses:
1. "What pattern connects these?" → forces Claude to identify commonalities
2. "What component is failing?" → narrows to a specific failure mode
3. "Manufacturing root cause?" → pushes from symptoms to causes

Without step-by-step, Claude might skip directly to a superficial conclusion.

---

### 💻 Cell 9 — Run Root Cause Analysis

**What to do:**
```python
print("🔍 Generating Root Cause Analysis...\n")
root_causes = {}

for meta in cluster_metadata[:5]:  # Top 5 clusters (save API costs)
    cid = meta["cluster_id"]
    print(f"  Cluster {cid} ({meta['ticket_count']} tickets)...")
    rca = generate_root_cause(cid, cluster_metadata, df)
    root_causes[cid] = rca
    print(f"  ✅ Done\n")

with open("data/processed/root_causes.json", "w") as f:
    json.dump({str(k): v for k, v in root_causes.items()}, f, indent=2)

print(f"✅ Saved root cause analysis for {len(root_causes)} clusters")
```

**Why only top 5 clusters?**
Each Claude call costs ~$0.002 and takes 2-3 seconds. Processing all clusters is fine for small numbers, but limiting to top 5 saves costs during development. In production (via FastAPI), you'd process all clusters.

---

### 📘 Cell 10 — Use Case 3: Anomaly Explanation Markdown

**What to write:**
Explain that Isolation Forest detected abnormal days but doesn't explain WHY they were abnormal. Claude takes the anomaly day's statistics (which products spiked, which components failed, geographic spread) and generates a human-readable explanation.

---

### 💻 Cell 11 — Anomaly Explanation Function

**What to do:**
```python
def explain_anomaly(anomaly_date, daily_df, ticket_df):
    """Generate a human-readable explanation for an anomaly day."""
    
    day_data = daily_df[daily_df["date"] == anomaly_date].iloc[0]
    day_tickets = ticket_df[ticket_df["date"] == anomaly_date]
    
    top_products = day_tickets["product_name"].value_counts().head(3).to_dict()
    top_components = day_tickets["component"].value_counts().head(3).to_dict()
    severity_dist = day_tickets["severity"].value_counts().to_dict()
    regions = day_tickets["region"].value_counts().to_dict()
    
    prompt = f"""You are a quality intelligence analyst. An anomaly was detected.

**Date:** {anomaly_date.date() if hasattr(anomaly_date, 'date') else anomaly_date}
**Ticket Count:** {day_data['ticket_count']:.0f} (normal average: ~{daily_df['ticket_count'].mean():.0f}/day)
**Anomaly Score:** {day_data['anomaly_score']:.3f}
**Average Severity:** {day_data['avg_severity']:.2f} (scale: 0=Low, 1=Med, 2=Crit)
**Critical Tickets:** {day_data['critical_count']:.0f}

**Top Products:** {top_products}
**Top Components:** {top_components}
**Severity Breakdown:** {severity_dist}
**Geographic Spread:** {regions}

Provide a 2-3 sentence explanation:
1. What likely caused this spike?
2. Which product/component is the primary driver?
3. Is this a batch defect, seasonal pattern, or one-off event?"""

    result = call_claude(
        prompt,
        system="You are a product quality anomaly analyst. Be specific and data-driven.",
        max_tokens=400
    )
    return result.text
```

**What context is critical for anomaly explanation:**
- **Normal average** — so Claude can say "250% above normal" instead of just "350 tickets"
- **Top products/components** — narrows the cause to specific items
- **Geographic spread** — one region = localized issue, all regions = systemic
- **Severity breakdown** — all Critical = safety issue, all Low = minor inconvenience

---

### 💻 Cell 12 — Run Anomaly Explanations

**What to do:**
```python
print("🚨 Generating Anomaly Explanations...\n")
anomaly_explanations = {}

for _, row in anomaly_days.head(5).iterrows():
    date_str = str(row["date"].date())
    print(f"  {date_str} ({row['ticket_count']:.0f} tickets)...")
    explanation = explain_anomaly(row["date"], daily, df)
    anomaly_explanations[date_str] = explanation
    print(f"  ✅ Done\n")

with open("data/processed/anomaly_explanations.json", "w") as f:
    json.dump(anomaly_explanations, f, indent=2)

print(f"✅ Saved {len(anomaly_explanations)} anomaly explanations")
```

---

### 💻 Cell 13 — Display All Results Together

**What to do:**
```python
print("=" * 70)
print("📊 COMPLETE AI ANALYSIS REPORT")
print("=" * 70)

print("\n\n🔍 CLUSTER SUMMARIES\n")
for cid, summary in cluster_summaries.items():
    print(f"  Cluster {cid}:")
    print(f"  {summary}")
    print()

print("\n🧠 ROOT CAUSE ANALYSIS\n")
for cid, rca in root_causes.items():
    print(f"  Cluster {cid}:")
    print(f"  {rca}")
    print()

print("\n🚨 ANOMALY EXPLANATIONS\n")
for date, explanation in anomaly_explanations.items():
    print(f"  {date}:")
    print(f"  {explanation}")
    print()
```

---

### 💻 Cell 14 — Save Everything

**What to do:**
```python
# Verify all output files exist
output_files = [
    "data/processed/cluster_summaries.json",
    "data/processed/root_causes.json", 
    "data/processed/anomaly_explanations.json",
]

print("📁 Output files:")
for f in output_files:
    exists = "✅" if os.path.exists(f) else "❌"
    print(f"   {exists} {f}")

print("\n🎉 Claude integration complete!")
print("   These files are ready for the Dashboard.")
```

**What you've created:**

| File | Contents | Dashboard Tab |
|---|---|---|
| `cluster_summaries.json` | Human-readable summary per cluster | Issue Clusters tab |
| `root_causes.json` | Root cause hypothesis + actions per cluster | Root Cause Analysis tab |
| `anomaly_explanations.json` | Explanation per anomaly day | Anomaly Alerts tab |

---

## 🔗 How Claude Integration Connects to Dashboard

| Claude Output | Dashboard Component |
|---|---|
| Cluster summary | Shown when user clicks a cluster in the t-SNE scatter plot |
| Root cause hypothesis | Displayed in the RCA tab with confidence badges |
| Anomaly explanation | Shown alongside the anomaly timeline chart |

---

## 💰 Cost Estimation

| Use Case | Calls | Tokens/call | Cost/call | Total |
|---|---|---|---|---|
| Cluster summaries | ~10 | ~500 | ~$0.002 | ~$0.02 |
| Root cause analysis | ~5 | ~800 | ~$0.003 | ~$0.015 |
| Anomaly explanations | ~5 | ~600 | ~$0.002 | ~$0.01 |
| **Total** | **~20** | | | **~$0.05** |

Your daily budget cap is $1.00. This notebook uses ~$0.05. You have plenty of margin.

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not loading `.env` file | `CLAUDE_API_KEY` is None → API call crashes | Ensure `load_dotenv()` runs and `.env` has the key |
| Sending too many sample tickets | Prompt exceeds context window → truncated/error | Limit to 5 samples, truncate to 200 chars each |
| Vague prompts like "analyze this" | Generic, useless output | Be specific: persona + context + exact output format |
| Not saving JSON outputs | Dashboard can't load summaries | Always save to `data/processed/` |
| Calling Claude in a loop without caching | Same cluster re-analyzed = wasted money | Use the project client (has DuckDB cache built in) |
| Not handling API errors | One failure kills the entire loop | Wrap each call in try/except, save partial results |

---

## 🧠 Interview Tips for Claude Integration

**Q: "Why did you use Claude instead of a simpler summarization method?"**
A: "Simpler methods like extractive summarization (picking the most representative sentence) lack domain understanding. Claude can hypothesize root causes, suggest actions, and generate executive-quality reports — capabilities that rule-based systems can't match."

**Q: "How do you prevent Claude from hallucinating?"**
A: "I ground Claude's responses in actual data context — cluster keywords from TF-IDF, ticket counts from DBSCAN, severity distributions from the dataset. The prompts explicitly include real statistics so Claude references verified numbers, not invented ones."

**Q: "How do you manage Claude API costs?"**
A: "Three layers: response caching in DuckDB (same prompt = cached response, $0 cost), daily budget cap ($1/day enforced in code), and rate limiting via SlowAPI (10 calls/minute max per IP)."
