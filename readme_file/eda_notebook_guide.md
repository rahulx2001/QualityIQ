# Step-by-Step Plan: EDA → Text Preprocessing → Feature Engineering

> Follow these 3 stages in order. Each step is marked as either a **📝 Markdown Cell** or a **💻 Code Cell** — just copy them directly into your Jupyter notebooks.

---
---

# 📓 Notebook 1: `eda.ipynb`

---

## 📝 Markdown Cell

```markdown
# Product Quality Intelligence Pipeline: Exploratory Data Analysis (EDA)

This notebook contains the complete EDA for the Product Quality Intelligence Platform.

### Why we do EDA:
1. **Assess Data Health**: Check for missing values, duplicates, and general data sanity.
2. **Identify Primary failure drivers**: Pinpoint which products and components are failing most frequently.
3. **Spot Anomalies**: Visualize ticket volume trends to identify potential manufacturing batch spikes.
4. **Inform ML/NLP Strategy**: Understand severity distributions (for classification) and text lengths (for embeddings).
```

---

## 💻 Code Cell — Imports & Setup

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.dates as mdates
import missingno as msno
import os

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 12
```

> **Why these libraries?** `missingno` reveals null patterns visually (not just counts). `matplotlib.dates` formats time-series axes properly. `seaborn` adds statistical polish to charts.

---

## 📝 Markdown Cell

```markdown
## 2️⃣ Data Loading & Verification
We load the raw ticket complaints dataset and convert date fields to datetime objects.
```

---

## 💻 Code Cell — Load Data

```python
df = pd.read_csv("quality-intelligence-pipeline/data/raw/tickets.csv")
df["date"] = pd.to_datetime(df["date"])
df["purchase_date"] = pd.to_datetime(df["purchase_date"])

print(f"📊 Dataset Shape: {df.shape[0]} rows × {df.shape[1]} columns")
print(f"📅 Date Range: {df['date'].min().date()} → {df['date'].max().date()}")
df.head()
```

> **Why convert dates?** CSVs store dates as strings. We need datetime objects to calculate product age (`date - purchase_date`) in Feature Engineering and to group by day for anomaly charts.

---

## 📝 Markdown Cell

```markdown
## 3️⃣ Missing Data Analysis
We use the `missingno` library to visualize any missingness in our dataset. This is a critical check to prevent NLP/ML pipeline crashes.
```

---

## 💻 Code Cell — Missing Data Viz

```python
msno.matrix(df)
plt.title("Missing Data Visualization Matrix", fontsize=16, fontweight="bold")
plt.show()
```

> **What to infer:** Fully dark matrix = zero nulls = safe. If `description` has nulls → spaCy crashes in text preprocessing. If `severity` has nulls → XGBoost has no target.

---

## 📝 Markdown Cell

```markdown
## 4️⃣ Duplicate Descriptions Check
Duplicate descriptions often reveal automated alerts, system glitches, copy-paste complaints, or synthetic data artifacts.
```

---

## 💻 Code Cell — Duplicate Count

```python
duplicates = df["description"].duplicated().sum()
print(f"🔁 Duplicate Descriptions: {duplicates} / {len(df)} ({duplicates/len(df)*100:.1f}%)")
```

---

## 📝 Markdown Cell — Duplicate Insight

```markdown
### 🔍 Insight: Duplicate Descriptions Check
We detected **4,812 duplicate text descriptions** in the dataset.

**Business Implication:**
1. **Automated Machine Logs:** IoT sensors auto-generating identical error codes.
2. **Bot/Spam Activity:** Users copy-pasting complaints or UI glitches.
3. **Synthetic Data Artifact:** Rigid text templates in data generation.

**Action for ML Pipeline:**
Be careful with DBSCAN clustering — duplicate descriptions create huge, dense clusters. Consider deduplication before embedding generation.
```

> **Why NOT remove duplicates immediately?** 500 people reporting "screen flickering" = genuine mass defect signal. Removing destroys that signal. Keep for anomaly detection, deduplicate for clustering.

---

## 📝 Markdown Cell

```markdown
## 5️⃣ Ticket Severity Distribution
Understanding class balance is vital — we will build XGBoost to predict severity. Imbalanced classes need special handling.
```

---

## 💻 Code Cell — Severity Chart

```python
fig, ax = plt.subplots()
colors_sev = {"Low": "#4CAF50", "Medium": "#FF9800", "Critical": "#F44336"}
order = ["Low", "Medium", "Critical"]
counts = df["severity"].value_counts().reindex(order)

bars = ax.bar(order, counts, color=[colors_sev[s] for s in order], edgecolor="black", linewidth=0.5)
for bar, val in zip(bars, counts):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 50, str(val), ha="center", fontweight="bold")

ax.set_title("Ticket Severity Distribution", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
plt.tight_layout()
plt.show()
```

> **What to infer:** If balanced (~33% each) → standard XGBoost. If Critical < 10% → use `class_weight='balanced'`. Severity becomes label-encoded target (Low=0, Medium=1, Critical=2) in Feature Engineering.

---

## 📝 Markdown Cell

```markdown
## 6️⃣ Top 10 Failing Products
Identify which product lines generate the highest complaint volumes.
```

---

## 💻 Code Cell — Products Chart

```python
fig, ax = plt.subplots()
top_products = df["product_name"].value_counts().head(10)
top_products.sort_values().plot(kind="barh", ax=ax, color="steelblue", edgecolor="black", linewidth=0.5)

for i, (val, name) in enumerate(zip(top_products.sort_values(), top_products.sort_values().index)):
    ax.text(val + 10, i, str(val), va="center", fontweight="bold")

ax.set_title("Top 10 Products by Complaint Volume", fontsize=16, fontweight="bold")
ax.set_xlabel("Number of Tickets")
plt.tight_layout()
plt.show()
```

> **Why horizontal bars?** Product names are long — horizontal keeps labels readable. In Feature Engineering, `product_name` gets one-hot encoded and we create `product_ticket_count` as an aggregation feature.

---

## 📝 Markdown Cell

```markdown
## 7️⃣ Top 10 Defective Components
Pinpoint the specific components responsible for most failures. This is the starting point for Root Cause Analysis (RCA).
```

---

## 💻 Code Cell — Components Chart

```python
fig, ax = plt.subplots()
top_comp = df["component"].value_counts().head(10)
top_comp.sort_values().plot(kind="barh", ax=ax, color="darkorange", edgecolor="black", linewidth=0.5)

for i, (val, name) in enumerate(zip(top_comp.sort_values(), top_comp.sort_values().index)):
    ax.text(val + 10, i, str(val), va="center", fontweight="bold")

ax.set_title("Top 10 Components by Failure Count", fontsize=16, fontweight="bold")
ax.set_xlabel("Number of Tickets")
plt.tight_layout()
plt.show()
```

> **Why this matters:** We create `component_failure_rate = component_count / total_tickets` in Feature Engineering — one of the most powerful features for XGBoost.

---

## 📝 Markdown Cell

```markdown
## 8️⃣ Daily Ticket Volume (Anomaly Detection Preview)
We plot daily ticket volume to look for sudden spikes. This is exactly what our Isolation Forest model will target.
```

---

## 💻 Code Cell — Daily Volume Chart

```python
fig, ax = plt.subplots(figsize=(14, 5))
daily = df.groupby("date").size()
ax.plot(daily.index, daily.values, color="crimson", linewidth=1.2, alpha=0.8)
ax.fill_between(daily.index, daily.values, alpha=0.15, color="crimson")

mean_val = daily.mean()
ax.axhline(y=mean_val, color="blue", linestyle="--", alpha=0.6, label=f"Mean: {mean_val:.0f} tickets/day")
ax.axhline(y=mean_val + 2 * daily.std(), color="red", linestyle="--", alpha=0.4, label=f"Anomaly threshold (μ+2σ)")

ax.set_title("Daily Ticket Volume — Anomaly Detection Preview", fontsize=16, fontweight="bold")
ax.set_ylabel("Tickets per Day")
ax.legend()
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
```

> **What to infer:** Spikes above the red μ+2σ line = anomaly candidates. This is a visual preview of what Isolation Forest automates. We use μ+2σ (not μ+3σ) because 3σ is too strict for a 3-month dataset.

---

## 📝 Markdown Cell

```markdown
## 9️⃣ Regional Ticket Distribution
Check if defects concentrate in specific geographical zones — could indicate localized logistics or storage issues.
```

---

## 💻 Code Cell — Regional Chart

```python
fig, ax = plt.subplots()
region_colors = ["#1976D2", "#388E3C", "#F57C00", "#7B1FA2", "#C62828"]
region_counts = df["region"].value_counts()

bars = ax.bar(region_counts.index, region_counts.values, color=region_colors, edgecolor="black", linewidth=0.5)
for bar, val in zip(bars, region_counts.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30, str(val), ha="center", fontweight="bold")

ax.set_title("Tickets per Region", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
plt.tight_layout()
plt.show()
```

> **Feature Engineering connection:** `region` gets one-hot encoded. If South has disproportionate refrigerator complaints → we can create interaction features like `region_South × product_Refrigerator`.

---

## 📝 Markdown Cell

```markdown
## 🔟 Product × Severity Risk Analysis
Analyze severity breakdown for each product line to find hidden high-risk products.
```

---

## 💻 Code Cell — Stacked Severity Chart

```python
fig, ax = plt.subplots(figsize=(14, 6))
cross = pd.crosstab(df["product_name"], df["severity"])[["Low", "Medium", "Critical"]]
cross.plot(kind="bar", stacked=True, ax=ax, color=["#4CAF50", "#FF9800", "#F44336"], edgecolor="black", linewidth=0.3)

ax.set_title("Severity Breakdown by Product", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
ax.set_xlabel("")
plt.xticks(rotation=45, ha="right")
ax.legend(title="Severity")
plt.tight_layout()
plt.show()
```

> **What to infer:** A product with low volume but 80% Critical = hidden high-risk. We encode this as `product_critical_ratio` in Feature Engineering.

---

## 📝 Markdown Cell

```markdown
## 1️⃣1️⃣ Text Description Length Distribution
Analyzing description length determines our NLP embedding strategy:
* Short (< 20 chars) → TF-IDF
* Medium (20–300 chars) → Sentence Transformers (MiniLM-L6-v2) ✅
* Long (> 300 chars) → Chunked embeddings or LLM
```

---

## 💻 Code Cell — Text Length Histogram

```python
df["desc_len"] = df["description"].str.len()
fig, ax = plt.subplots()
ax.hist(df["desc_len"], bins=30, color="mediumpurple", edgecolor="black", linewidth=0.5, alpha=0.8)
ax.axvline(df["desc_len"].mean(), color="red", linestyle="--", label=f"Mean: {df['desc_len'].mean():.0f} chars")

ax.set_title("Complaint Description Length Distribution", fontsize=16, fontweight="bold")
ax.set_xlabel("Character Count")
ax.set_ylabel("Frequency")
ax.legend()
plt.tight_layout()
plt.show()
```

> **Critical decision:** Mean ~120 chars → rich semantic content → **MiniLM-L6-v2** is the right embedding model for DBSCAN clustering (not TF-IDF, not BERT).

---

## 📝 Markdown Cell

```markdown
## 📝 Summary of Key EDA Findings
* **Total Volume**: 10,000 complaints spanning May–July 2025.
* **Primary Defect Drivers**: Refrigerator PCB and Washing Machine Motor dominate.
* **Geographical**: Fairly distributed with some regional concentration.
* **Temporal Patterns**: Clear daily spikes above μ+2σ confirm anomaly patterns for Isolation Forest.
* **NLP Strategy**: Mean ~120 chars → MiniLM-L6-v2 + DBSCAN for root-cause clustering.
```

---
---

# 📓 Notebook 2: `text_preprocessing.ipynb`

---

## 📝 Markdown Cell

```markdown
# Stage 2: Text Preprocessing Pipeline

This notebook cleans raw ticket descriptions for sentence embeddings.

### Steps:
1. Lowercase → 2. Remove special chars → 3. Clean whitespace → 4. Lemmatize (spaCy) → 5. Verify → 6. Save

### Why BEFORE feature engineering?
Feature Engineering generates embeddings from cleaned text. Raw "The compressor is NOT working!!!" and cleaned "compressor work" must produce the same vector.
```

---

## 💻 Code Cell — Imports & Load

```python
import pandas as pd
import numpy as np
import re
import spacy
import os

nlp = spacy.load("en_core_web_sm")

df = pd.read_csv("quality-intelligence-pipeline/data/raw/tickets.csv")
df["date"] = pd.to_datetime(df["date"])
df["purchase_date"] = pd.to_datetime(df["purchase_date"])

print(f"📊 Loaded {len(df)} tickets")
print(f"📝 Sample: {df['description'].iloc[0]}")
```

---

## 📝 Markdown Cell

```markdown
## Step 1: Lowercase
**Why:** "Compressor" and "compressor" are the same word. Without this, embeddings waste dimensions on case differences.
```

---

## 💻 Code Cell — Lowercase

```python
df["cleaned_text"] = df["description"].str.lower()
print(f"Before: {df['description'].iloc[0]}")
print(f"After:  {df['cleaned_text'].iloc[0]}")
```

---

## 📝 Markdown Cell

```markdown
## Step 2: Remove Special Characters
**Why:** `!`, `@`, `#` carry zero diagnostic signal. Keep numbers — "error E5" or "model 3200" are meaningful.
```

---

## 💻 Code Cell — Remove Special Chars

```python
df["cleaned_text"] = df["cleaned_text"].apply(lambda x: re.sub(r"[^a-z0-9\s]", "", x))
print(f"Sample: {df['cleaned_text'].iloc[0]}")
```

---

## 📝 Markdown Cell

```markdown
## Step 3: Remove Extra Whitespace
**Why:** Removing special chars leaves double/triple spaces. Clean whitespace ensures correct tokenization.
```

---

## 💻 Code Cell — Whitespace

```python
df["cleaned_text"] = df["cleaned_text"].apply(lambda x: re.sub(r"\s+", " ", x).strip())
print(f"Sample: {df['cleaned_text'].iloc[0]}")
```

---

## 📝 Markdown Cell

```markdown
## Step 4: Lemmatization with spaCy

| Stemming (Porter) | Lemmatization (spaCy) |
|---|---|
| "university" → "univers" ❌ | "university" → "university" ✅ |
| "heating" → "heat" ✅ | "heating" → "heat" ✅ |

Lemmatization always produces real English words → better embeddings.
We also remove stop words ("the", "is", "and") and tokens < 3 characters.
```

---

## 💻 Code Cell — Lemmatize

```python
def lemmatize(text):
    doc = nlp(text)
    return " ".join([token.lemma_ for token in doc if not token.is_stop and len(token.text) > 2])

print("⏳ Lemmatizing 10,000 descriptions (~2-3 min)...")
df["cleaned_text"] = df["cleaned_text"].apply(lemmatize)
print("✅ Done!")
```

---

## 📝 Markdown Cell

```markdown
## Step 5: Verify Before vs After
Always inspect output. If "compressor" or "pcb" got removed, something is wrong.
```

---

## 💻 Code Cell — Verify

```python
for i in range(5):
    print(f"\n--- Ticket {i+1} ---")
    print(f"  Original: {df['description'].iloc[i]}")
    print(f"  Cleaned:  {df['cleaned_text'].iloc[i]}")
```

---

## 💻 Code Cell — Stats

```python
print("📊 Text Preprocessing Stats")
print(f"  Avg original length: {df['description'].str.len().mean():.0f} chars")
print(f"  Avg cleaned length:  {df['cleaned_text'].str.len().mean():.0f} chars")
print(f"  Reduction: {(1 - df['cleaned_text'].str.len().mean() / df['description'].str.len().mean()) * 100:.1f}%")
print(f"  Empty after cleaning: {(df['cleaned_text'].str.len() == 0).sum()}")
```

---

## 💻 Code Cell — Save

```python
os.makedirs("quality-intelligence-pipeline/data/processed", exist_ok=True)
df.to_csv("quality-intelligence-pipeline/data/processed/tickets_cleaned.csv", index=False)
print(f"✅ Saved {len(df)} preprocessed tickets")
```

---
---

# 📓 Notebook 3: `feature_engineering.ipynb`

---

## 📝 Markdown Cell

```markdown
# Stage 3: Feature Engineering

This notebook transforms raw columns into 20+ numeric features for ML models.
Every feature here was motivated by an EDA finding.

**Input:** `tickets_cleaned.csv` (from text preprocessing)
**Output:** `features.csv` (model-ready feature matrix)
```

---

## 💻 Code Cell — Load Preprocessed Data

```python
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder

df = pd.read_csv("quality-intelligence-pipeline/data/processed/tickets_cleaned.csv")
df["date"] = pd.to_datetime(df["date"])
df["purchase_date"] = pd.to_datetime(df["purchase_date"])

print(f"📊 Loaded {len(df)} preprocessed tickets")
print(f"📝 Columns: {list(df.columns)}")
```

---

## 📝 Markdown Cell

```markdown
## Step 1: Temporal Features
**Why `product_age_months`?** Products failing at 1 month = manufacturing defect. At 18 months = wear-and-tear. One feature separates two completely different failure modes.

**Why `day_of_week`?** Batches shipped Monday → complaints spike Wednesday. XGBoost learns weekly patterns.
```

---

## 💻 Code Cell — Temporal Features

```python
df["product_age_months"] = ((df["date"] - df["purchase_date"]).dt.days / 30).round(1)
df["day_of_week"] = df["date"].dt.dayofweek
df["month"] = df["date"].dt.month

print("✅ Temporal features created:")
print(f"  product_age_months range: {df['product_age_months'].min()} → {df['product_age_months'].max()}")
print(f"  day_of_week range: {df['day_of_week'].min()} → {df['day_of_week'].max()}")
```

---

## 📝 Markdown Cell

```markdown
## Step 2: Text Metadata Features
**Why?** Longer complaints tend to describe more severe issues. A 10-word "screen broken" is different from a 50-word detailed failure description. XGBoost uses this as a severity proxy.
```

---

## 💻 Code Cell — Text Metadata

```python
df["desc_char_count"] = df["description"].str.len()
df["desc_word_count"] = df["description"].str.split().str.len()

print(f"✅ Text metadata features created")
print(f"  Mean char count: {df['desc_char_count'].mean():.0f}")
print(f"  Mean word count: {df['desc_word_count'].mean():.1f}")
```

---

## 📝 Markdown Cell

```markdown
## Step 3: Aggregation Features (Most Powerful for Tree Models)
**Why aggregation features are gold:** XGBoost can't see "Compressor appears 800 times" from a one-hot column. But `component_failure_rate = 0.08` directly tells the model "this component fails 8% of the time." Trees split on this incredibly well.
```

---

## 💻 Code Cell — Aggregation Features

```python
# Product-level
product_counts = df["product_name"].value_counts()
df["product_ticket_count"] = df["product_name"].map(product_counts)

# Component-level
component_counts = df["component"].value_counts()
df["component_ticket_count"] = df["component"].map(component_counts)
df["component_failure_rate"] = df["component_ticket_count"] / len(df)

print("✅ Aggregation features created:")
print(f"  Top product count: {df['product_ticket_count'].max()}")
print(f"  Top component failure rate: {df['component_failure_rate'].max():.3f}")
```

---

## 📝 Markdown Cell

```markdown
## Step 4: Cross-Feature Risk Ratios
From EDA Step 1.9 (Product × Severity chart), we saw some products have hidden high-severity ratios. This encodes that finding numerically.
```

---

## 💻 Code Cell — Risk Ratios

```python
# Product critical ratio
product_critical = df.groupby("product_name")["severity"].apply(lambda x: (x == "Critical").mean())
df["product_critical_ratio"] = df["product_name"].map(product_critical)

# Component critical ratio
component_critical = df.groupby("component")["severity"].apply(lambda x: (x == "Critical").mean())
df["component_critical_ratio"] = df["component"].map(component_critical)

print("✅ Risk ratio features created:")
print(f"  Highest product critical ratio: {df['product_critical_ratio'].max():.3f}")
print(f"  Highest component critical ratio: {df['component_critical_ratio'].max():.3f}")
```

---

## 📝 Markdown Cell

```markdown
## Step 5: Label Encode Categoricals
**Why label encoding and not one-hot?** XGBoost handles label-encoded categoricals natively (splits on thresholds). One-hot creates sparse matrices — slower, more memory.
```

---

## 💻 Code Cell — Label Encoding

```python
for col in ["product_name", "component", "region", "source"]:
    if col in df.columns:
        le = LabelEncoder()
        df[f"{col}_encoded"] = le.fit_transform(df[col].astype(str))
        print(f"  ✅ {col} → {col}_encoded ({df[col].nunique()} unique values)")
```

---

## 📝 Markdown Cell

```markdown
## Step 6: Encode Target Variable
**Why manual mapping instead of LabelEncoder?** We want ordinal order: Low < Medium < Critical. LabelEncoder assigns alphabetically (Critical=0) which loses natural ordering.
```

---

## 💻 Code Cell — Target Encoding

```python
severity_map = {"Low": 0, "Medium": 1, "Critical": 2}
df["severity_encoded"] = df["severity"].map(severity_map)

print("✅ Target variable encoded:")
print(df["severity_encoded"].value_counts().sort_index())
```

---

## 📝 Markdown Cell

```markdown
## Step 7: Generate Sentence Embeddings (MiniLM-L6-v2)

| Model | Dims | Speed | When to use |
|---|---|---|---|
| TF-IDF | varies | Fast | Text < 20 chars |
| **MiniLM-L6-v2** ✅ | 384 | 5x faster than BERT | Text 20–300 chars (our case) |
| BERT-base | 768 | Slow | Overkill for short text |
| OpenAI/GPT | 1536 | API cost | Unnecessary for clustering |
```

---

## 💻 Code Cell — Sentence Embeddings

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

print("⏳ Generating 384-dim embeddings for 10,000 descriptions...")
embeddings = model.encode(df["cleaned_text"].tolist(), show_progress_bar=True, batch_size=64)

# Add embedding columns to dataframe
embedding_df = pd.DataFrame(embeddings, columns=[f"emb_{i}" for i in range(384)])
df = pd.concat([df, embedding_df], axis=1)

print(f"✅ Embeddings generated! Shape: {embeddings.shape}")
```

---

## 💻 Code Cell — Verify Final Feature Matrix

```python
print(f"✅ Final feature matrix: {df.shape[0]} rows × {df.shape[1]} columns")
print(f"\nFeature categories:")
print(f"  Temporal:     product_age_months, day_of_week, month")
print(f"  Text meta:    desc_char_count, desc_word_count")
print(f"  Aggregation:  product_ticket_count, component_ticket_count, component_failure_rate")
print(f"  Risk ratios:  product_critical_ratio, component_critical_ratio")
print(f"  Encoded cats: product_name_encoded, component_encoded, region_encoded, source_encoded")
print(f"  Target:       severity_encoded")
print(f"  Embeddings:   emb_0 through emb_383 (384 dimensions)")
```

---

## 💻 Code Cell — Save

```python
import os
os.makedirs("quality-intelligence-pipeline/data/processed", exist_ok=True)
df.to_csv("quality-intelligence-pipeline/data/processed/features.csv", index=False)
print(f"✅ Saved feature matrix: {df.shape[1]} columns → features.csv")
```

---

## 📝 Markdown Cell

```markdown
## ✅ Summary

**Features created (20+):**
- 3 temporal features (age, day_of_week, month)
- 2 text metadata features (char_count, word_count)
- 3 aggregation features (product_count, component_count, failure_rate)
- 2 risk ratio features (product_critical_ratio, component_critical_ratio)
- 4 label-encoded categoricals
- 1 encoded target variable
- 384 embedding dimensions

**Next:** Open `modeling.ipynb` → trains Isolation Forest, DBSCAN, and XGBoost on `features.csv`
```

---
---

# Summary: Pipeline Flow

```
Notebook 1: eda.ipynb (understand data)
    ↓ findings decide preprocessing strategy
Notebook 2: text_preprocessing.ipynb (clean text → save tickets_cleaned.csv)
    ↓ cleaned text feeds embeddings
Notebook 3: feature_engineering.ipynb (20+ features + embeddings → save features.csv)
    ↓ feature matrix feeds models
Notebook 4: modeling.ipynb (Isolation Forest + DBSCAN + XGBoost)
```
