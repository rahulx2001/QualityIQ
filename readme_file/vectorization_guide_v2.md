# Vectorization Notebook — Complete Execution Guide

> This guide maps exactly to your `vectorization.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this**, **what to infer**, and **how it connects to the next notebook (Clustering)**.

---

## 🧭 Big Picture: Why Vectorization?

Computers can't read text. They only understand numbers. **Vectorization converts your cleaned complaint text into numbers** so ML algorithms (DBSCAN, KMeans, XGBoost) can work with them.

Think of it like GPS coordinates:
- "Delhi" → (28.61, 77.20)
- "Mumbai" → (19.07, 72.87)

Just like GPS lets you calculate Delhi is farther from Mumbai than Pune, vectorization lets you calculate "motor overheating" is closer in meaning to "engine too hot" than to "battery dead."

### Why TWO methods? Because each solves a different problem.

| Method | What It Produces | Real-World Analogy | We Use It For |
|---|---|---|---|
| **TF-IDF** | A score for how "special" each word is | A highlighter that marks the most important words in a textbook | Extracting top keywords for each cluster (e.g., "compressor, noise, vibration") |
| **Sentence Embeddings** (MiniLM-L6-v2) | A 384-number fingerprint of the sentence's meaning | A GPS coordinate for the meaning of a sentence | Grouping similar complaints together (clustering) |

**Why TF-IDF alone is NOT enough for clustering:**
TF-IDF only counts word overlap. "Motor overheating" and "engine too hot" share ZERO words but mean the same thing. TF-IDF would say they are 0% similar. Sentence embeddings understand meaning, not just words.

**Why embeddings alone are NOT enough for keywords:**
Embeddings are 384 mysterious numbers — you can't look at them and say "this cluster is about compressor noise." TF-IDF gives you readable words that you can show on a dashboard.

**Together, they complement each other perfectly.**

---

## 📂 What You Need Before Starting

| File | How To Get It | What It Contains |
|---|---|---|
| `data/processed/tickets_cleaned.csv` | Run `python -m src.nlp.preprocessor` | 10,000 tickets with `cleaned_text` column added |

If this file doesn't exist, run the preprocessor first. The vectorization notebook has a fallback that runs it automatically.

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
A markdown cell explaining that this notebook converts complaint text into numerical representations using two methods: TF-IDF (for keyword extraction) and Sentence Embeddings (for semantic clustering).

**Mention the input and output files:**
- **Input**: `data/processed/tickets_cleaned.csv`
- **Output**: `data/processed/tfidf_vectorizer.pkl`, `data/processed/tfidf_matrix.pkl`, `data/processed/embeddings.npy`

---

### 💻 Cell 2 — Imports & Setup

**What to do:**
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import pickle
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
from sklearn.decomposition import PCA

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (12, 6)
```

**Why these libraries?**

| Library | What It Does | Why Not Something Else? |
|---|---|---|
| `TfidfVectorizer` (sklearn) | Converts text → word importance scores | Industry standard. `CountVectorizer` exists but doesn't account for word rarity |
| `SentenceTransformer` | Converts text → 384-dim meaning vectors | `Word2Vec` gives per-word vectors, not per-sentence. We need sentence-level meaning. |
| `PCA` | Reduces 384 dimensions → 2 for visualization | `t-SNE` is better for cluster visualization (we use it in the next notebook) but PCA is faster for a quick preview |
| `pickle` | Saves Python objects (vectorizer, matrix) to disk | Like saving a video game — reload later without re-doing work |

**Why `import time`?**
To measure how long each step takes. Sentence embedding takes 10-20 seconds. Knowing this helps you plan — if it took 5 minutes, something is wrong.

---

### 📘 Cell 3 — Data Loading Markdown

**What to write:**
Brief explanation that you're loading the preprocessed ticket data with the `cleaned_text` column.

---

### 💻 Cell 4 — Load Data

**What to do:**
```python
processed_path = "data/processed/tickets_cleaned.csv"

if os.path.exists(processed_path):
    df = pd.read_csv(processed_path)
    print(f"✅ Loaded: {df.shape[0]} rows × {df.shape[1]} columns")
else:
    raise FileNotFoundError("Run preprocessor.py first!")

print(f"\n🔤 Sample cleaned_text:")
print(f'   "{df["cleaned_text"].iloc[0]}"')
print(f'   "{df["cleaned_text"].iloc[1]}"')
```

**What to expect:**
```
✅ Loaded: 10000 rows × 19 columns

🔤 Sample cleaned_text:
   "timer coolbreeze completely wrong show run hour purchase reliance digital"
   "washing machine drum loud rattle noise spin cycle month old"
```

**What to verify:**
- `cleaned_text` column exists
- Text is lowercase, no punctuation, no stopwords ("the", "is", "my" removed)
- Domain words like "compressor", "motor", "pcb" are preserved

**Why this matters:**
If `cleaned_text` still has stopwords or uppercase, your TF-IDF will waste features on useless words like "THE" and "IS" instead of meaningful words like "compressor" and "overheat."

---

### 📘 Cell 5 — TF-IDF Explanation Markdown

**What to write:**
Explain TF-IDF in simple terms:
- **TF (Term Frequency)** = how often a word appears in ONE complaint
- **IDF (Inverse Document Frequency)** = how rare the word is across ALL 10,000 complaints
- **TF × IDF** = words that are frequent in one complaint BUT rare overall get the highest score

Example: "compressor" appears often in refrigerator complaints but rarely in washing machine complaints → high TF-IDF in refrigerator tickets.

---

### 💻 Cell 6 — TF-IDF Computation

**What to do:**
```python
tfidf_vectorizer = TfidfVectorizer(
    max_features=500,
    min_df=5,
    max_df=0.95,
    ngram_range=(1, 2),
)

tfidf_matrix = tfidf_vectorizer.fit_transform(df["cleaned_text"])

print(f"📐 Matrix shape: {tfidf_matrix.shape}")
print(f"   → {tfidf_matrix.shape[0]} complaints × {tfidf_matrix.shape[1]} features")
```

**What each parameter means (CRITICAL to understand for interviews):**

| Parameter | Value | Plain English | What Happens If Wrong |
|---|---|---|---|
| `max_features=500` | Keep only the 500 most important words | Like keeping only the 500 most-used tools in a workshop — enough to cover all common repairs | Too low (50) = lose important domain words. Too high (5000) = matrix is noisy and slow |
| `min_df=5` | A word must appear in at least 5 complaints | Removes typos like "compressorr" or ultra-rare words that appeared once by accident | Too high (100) = removes valid but uncommon words. Too low (1) = keeps typos |
| `max_df=0.95` | A word can't appear in more than 95% of complaints | Removes words like "product" that appear in every complaint — they tell you nothing | Too low (0.5) = removes common but useful words. Too high (0.99) = keeps filler words |
| `ngram_range=(1, 2)` | Include single words AND two-word phrases | "compressor" AND "compressor noise" both become features | `(1,1)` = only single words, loses phrases. `(1,3)` = includes 3-word phrases, slower |

**What `fit_transform` does (two steps in one):**
1. **fit** = scan all 10,000 complaints, learn the vocabulary (which 500 words to keep)
2. **transform** = convert each complaint into a vector of 500 TF-IDF scores

**What the output matrix looks like conceptually:**
```
                compressor  noise  motor  overheat  battery  screen  ... (500 columns)
Complaint 1:      0.45      0.31   0.00    0.00     0.00     0.00   ...
Complaint 2:      0.00      0.00   0.52    0.38     0.00     0.00   ...
Complaint 3:      0.00      0.00   0.00    0.00     0.61     0.00   ...
```
- Each row = one complaint
- Each column = one word from the vocabulary
- Each number = how "important" that word is for that complaint
- Most numbers are 0 (sparse) because each complaint only mentions a few words

**Why sparse?** A complaint about motors will have 0.0 for "battery", "screen", "refrigerator", etc. Out of 500 features, only ~10-20 are non-zero per complaint. This saves massive memory.

---

### 💻 Cell 7 — Inspect TF-IDF Vocabulary

**What to do:**
```python
feature_names = tfidf_vectorizer.get_feature_names_out()
print(f"📚 Vocabulary size: {len(feature_names)} terms")
print(f"\n🔤 First 20 terms: {list(feature_names[:20])}")

# Top words by average importance
mean_tfidf = tfidf_matrix.mean(axis=0).A1
top_indices = mean_tfidf.argsort()[-20:][::-1]

print(f"\n⭐ Top 20 most important words across ALL complaints:")
for i, idx in enumerate(top_indices):
    print(f"   {i+1:2d}. {feature_names[idx]:20s} (avg TF-IDF: {mean_tfidf[idx]:.4f})")
```

**What to infer:**
- Top words should be domain-relevant: "motor", "compressor", "battery", "noise", "overheat", "pcb"
- If you see generic words like "product" or "issue" at the top → your `max_df` threshold needs to be lower (try 0.8)
- Bi-grams like "compressor noise" or "screen flicker" are gold — they capture compound failure patterns
- These top keywords will be used in the clustering notebook to label each cluster

**What NOT to do:**
Don't worry about the exact numbers. TF-IDF scores are relative — 0.45 doesn't mean "45% important." It's only meaningful when comparing words within the same complaint.

---

### 📘 Cell 8 — Sentence Embeddings Explanation Markdown

**What to write:**
Explain that unlike TF-IDF which counts words, sentence embeddings understand **meaning**:

- "Motor overheating" ≈ "Engine runs too hot" → close in vector space (similar meaning)
- "Motor overheating" ≠ "Battery dead" → far apart in vector space (different meaning)

Explain what "384-dimensional vector" means in simple terms:
- Imagine describing a person with 2 numbers: height (180cm), weight (75kg) → can distinguish some people
- Now use 384 numbers: height, weight, age, shoe size, arm length, hair color... → can distinguish almost everyone
- Each complaint gets 384 numbers that capture extremely fine-grained meaning

Explain why **MiniLM-L6-v2** specifically:
- Fast (14K sentences/second)
- Small (80MB download)
- Good quality for short texts (our complaints are ~120 characters)
- Free and open-source (no API costs like OpenAI embeddings)

---

### 💻 Cell 9 — Generate Sentence Embeddings

**What to do:**
```python
print("🔄 Loading sentence transformer model...")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

print(f"🔄 Encoding {len(df)} complaints into 384-dim vectors...")
embeddings = embedding_model.encode(
    df["cleaned_text"].tolist(),
    show_progress_bar=True,
    batch_size=256,
    normalize_embeddings=True,
)

print(f"📐 Embeddings shape: {embeddings.shape}")
print(f"   → {embeddings.shape[0]} complaints, each as {embeddings.shape[1]} numbers")
print(f"   → Memory: {embeddings.nbytes / 1024 / 1024:.1f} MB")
```

**What each parameter means:**

| Parameter | Value | Why |
|---|---|---|
| `show_progress_bar=True` | Shows encoding progress | So you know it's working, not frozen |
| `batch_size=256` | Process 256 complaints at a time | Too high = memory crash. Too low = slow. 256 is the sweet spot |
| `normalize_embeddings=True` | Makes all vectors unit length | Without this, longer texts get artificially larger vectors. Normalization makes similarity comparisons fair |

**What the output looks like:**
```
Embeddings shape: (10000, 384)
   → 10000 complaints, each as 384 numbers
   → Memory: 14.6 MB
```

**What `normalize_embeddings=True` does and why it matters:**
Without normalization:
- Short complaint "motor broken" → vector with small numbers (magnitude ~0.3)
- Long complaint "the washing machine motor has been making terrible noise for two weeks" → vector with larger numbers (magnitude ~0.8)
- Cosine similarity would be biased towards longer texts

With normalization: both vectors have magnitude = 1.0, so similarity is purely about **meaning direction**, not text length.

**How long should this take?**
- First run: 20-30 seconds (downloads 80MB model + encodes)
- Subsequent runs: 10-15 seconds (model is cached locally)
- If it takes more than 2 minutes, something is wrong

---

### 📘 Cell 10 — Similarity Verification Markdown

**What to write:**
Explain that before trusting 384 mysterious numbers, you should verify they actually capture meaning by checking: "Does the model think similar complaints are similar?"

---

### 💻 Cell 11 — Verify Embedding Quality (Similarity Check)

**What to do:**
```python
from sklearn.metrics.pairwise import cosine_similarity

query_idx = 0
query_embedding = embeddings[query_idx].reshape(1, -1)
similarities = cosine_similarity(query_embedding, embeddings)[0]

top_5_indices = similarities.argsort()[-6:-1][::-1]

print(f"🔍 Query: \"{df['description'].iloc[query_idx][:120]}\"")
print(f"\n📋 Top 5 most similar:")
for rank, idx in enumerate(top_5_indices, 1):
    print(f"   {rank}. Sim={similarities[idx]:.3f}: \"{df['description'].iloc[idx][:120]}\"")
```

**What is Cosine Similarity? (Plain English)**

Imagine two arrows starting from the same point:
- If they point in the **same direction** → cosine similarity = 1.0 (identical meaning)
- If they're **perpendicular** (90°) → cosine similarity = 0.0 (unrelated)
- If they point in **opposite directions** → cosine similarity = -1.0 (opposite meaning)

We normalized our embeddings, so similarity ranges from 0 to 1:
- **0.8+ = very similar** (almost certainly the same issue type)
- **0.5-0.8 = related** (same product or similar component)
- **< 0.3 = unrelated** (completely different issues)

**What to infer:**
- If Query is about "refrigerator compressor noise" and Top 5 are all about compressor/cooling issues → **embeddings work!** ✅
- If Top 5 are random/unrelated → something went wrong in preprocessing (check `cleaned_text`)

**Why this check is critical:**
If you skip this and go straight to clustering with bad embeddings, your clusters will be garbage — random groupings with no coherent theme. This 30-second check saves you hours of debugging later.

**Pro tip for interviews:**
"I validated my embedding quality by checking nearest-neighbor semantic similarity before using them for downstream clustering. The top-5 most similar tickets were semantically coherent, confirming the model captures domain-specific meaning."

---

### 📘 Cell 12 — PCA Visualization Markdown

**What to write:**
Explain that you're reducing 384 dimensions to 2 so you can plot and visually check if complaints naturally group by product category.

---

### 💻 Cell 13 — PCA Visualization

**What to do:**
```python
pca = PCA(n_components=2, random_state=42)
coords_2d = pca.fit_transform(embeddings)

print(f"Variance explained: {pca.explained_variance_ratio_.sum()*100:.1f}%")

fig, ax = plt.subplots(figsize=(12, 8))
categories = df["product_category"].unique()
colors = plt.cm.Set2(np.linspace(0, 1, len(categories)))

for cat, color in zip(categories, colors):
    mask = df["product_category"] == cat
    ax.scatter(coords_2d[mask, 0], coords_2d[mask, 1],
              c=[color], label=cat, alpha=0.3, s=10)

ax.set_title("Complaint Embedding Space (PCA → 2D)", fontsize=14, fontweight="bold")
ax.legend(markerscale=3)
plt.tight_layout()
plt.show()
```

**📊 Chart: PCA 2D Scatter Plot — Colored by Product Category**

**What to look for:**
- **Colored regions forming?** If same-colored dots group together → complaints about the same product naturally cluster → great news for DBSCAN
- **Mixed blob?** If all colors are randomly scattered → text descriptions group by **issue type** (noise, overheating, dead) rather than by product → also fine, just a different insight

**Why PCA and not t-SNE here?**
- PCA runs in < 1 second. t-SNE takes 30-60 seconds.
- PCA gives a quick "is there structure?" preview. We save t-SNE for the final clustering visualization in the next notebook.
- PCA preserves **global** distances; t-SNE preserves **local** neighborhoods. Both are useful but for different purposes.

**What does "variance explained" mean?**
- If PCA says "variance explained: 15%" → the 2D map captures only 15% of the patterns in 384D
- Don't worry if this is low — 384 dimensions compressed to 2 always loses information
- The actual clustering works in full 384D, not this 2D projection

---

### 💻 Cell 14 — Save Everything to Disk

**What to do:**
```python
os.makedirs("data/processed", exist_ok=True)

with open("data/processed/tfidf_vectorizer.pkl", "wb") as f:
    pickle.dump(tfidf_vectorizer, f)
with open("data/processed/tfidf_matrix.pkl", "wb") as f:
    pickle.dump(tfidf_matrix, f)

np.save("data/processed/embeddings.npy", embeddings)
np.save("data/processed/pca_2d.npy", coords_2d)

print("✅ All files saved to data/processed/")
```

**What you're saving and why:**

| File | What's Inside | Who Uses It Next | Size |
|---|---|---|---|
| `tfidf_vectorizer.pkl` | The learned vocabulary + IDF weights | Clustering notebook (to extract keywords) | ~50 KB |
| `tfidf_matrix.pkl` | 10,000 × 500 sparse TF-IDF scores | Clustering notebook (keyword extraction per cluster) | ~2 MB |
| `embeddings.npy` | 10,000 × 384 dense embedding vectors | Clustering notebook (DBSCAN/KMeans input) | ~15 MB |
| `pca_2d.npy` | 10,000 × 2 coordinates for quick plotting | Dashboard (overview scatter plot) | ~80 KB |

**Why `.pkl` for TF-IDF and `.npy` for embeddings?**
- `.pkl` (pickle) = Python's general-purpose serializer. Works for any Python object (vectorizers, models, etc.)
- `.npy` (numpy) = Optimized for numeric arrays. 10x faster to load/save than pickle for arrays. Since embeddings are just a matrix of numbers, `.npy` is the right format.

---

### 📘 Cell 15 — Summary Markdown

**What to write:**
A summary table of what was created:

| Output | Shape | Purpose | Used By |
|---|---|---|---|
| `tfidf_vectorizer.pkl` | 500-word vocabulary | Extract keywords per cluster | `clustering.ipynb` |
| `tfidf_matrix.pkl` | (10000, 500) sparse | Word importance per complaint | `clustering.ipynb` |
| `embeddings.npy` | (10000, 384) dense | Semantic meaning of each complaint | `clustering.ipynb` |
| `pca_2d.npy` | (10000, 2) | 2D coordinates for quick plots | Dashboard |

State: **Next step → Open `clustering.ipynb`**

---

## 🔗 How Vectorization Connects to Clustering

| What Vectorization Produced | How Clustering Uses It |
|---|---|
| `embeddings.npy` (384-dim vectors) | DBSCAN uses these to find which complaints are "close" in meaning |
| `tfidf_matrix.pkl` (word importance) | After clusters are found, average TF-IDF within each cluster → top keywords per cluster |
| `tfidf_vectorizer.pkl` (vocabulary) | Maps column indices back to readable words (column 42 = "compressor") |

**Without vectorization, clustering is impossible** — you can't measure "distance between two sentences" without numbers.

---

## ⏱️ Expected Timing

| Step | Time |
|---|---|
| Imports + data loading | < 5 seconds |
| TF-IDF computation | < 2 seconds |
| Sentence embedding model load | 5-10 seconds (first time: downloads 80MB) |
| Encoding 10,000 complaints | 10-20 seconds |
| PCA + plotting | < 2 seconds |
| **Total** | **~30 seconds** |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Using `description` instead of `cleaned_text` | TF-IDF wastes features on "the", "is", "my" | Always use the `cleaned_text` column |
| Forgetting `normalize_embeddings=True` | Longer complaints get artificially higher similarity | Always normalize |
| Setting `max_features=50` | Loses important domain words | Use 300-500 for our dataset size |
| Not saving the vectorizer | Can't extract keywords later (vocabulary is lost) | Always pickle the vectorizer, not just the matrix |
| Calling `fit_transform` on test data later | Vocabulary changes between train/test | Use `fit_transform` once, then `transform` only for new data |
