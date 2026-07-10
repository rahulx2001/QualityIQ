# Clustering Notebook — Complete Execution Guide

> This guide maps exactly to your `clustering.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, **what to infer**, and **how it feeds into Claude Integration**.

---

## 🧭 Big Picture: Why Clustering?

You have 10,000 complaints. Reading all of them is impossible. **Clustering automatically sorts them into groups** — like a mail sorter that puts all "motor noise" letters in one pile and all "battery dead" letters in another.

After clustering, you can say: "Cluster 3 contains 234 complaints about washing machine drum noise in Region South" — instead of reading 234 individual tickets.

### Why TWO clustering algorithms?

| Algorithm | Philosophy | You Decide | Outliers? | Our Use |
|---|---|---|---|---|
| **KMeans** | "Split everything into exactly K groups" | How many groups (K) | ❌ No — every point must belong somewhere | **Step 1**: Find the optimal number of clusters |
| **DBSCAN** | "Find natural dense groups, mark weird points as noise" | How close is "close enough" (eps) | ✅ Yes — weird complaints get label = -1 | **Step 2**: The actual final clustering |

**Why not just KMeans?**
KMeans forces EVERY complaint into a cluster, even gibberish or one-off weirdness. DBSCAN says "these 50 complaints don't fit anywhere" and labels them as noise. In real-world data, noise exists — pretending it doesn't gives worse clusters.

**Why not just DBSCAN?**
DBSCAN needs a good `eps` parameter. The Elbow Method from KMeans helps us understand how many natural groups exist — which gives us a sanity check on DBSCAN's results.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/tickets_cleaned.csv` | `preprocessor.py` | 10K tickets with `cleaned_text` column |
| `data/processed/embeddings.npy` | `vectorization.ipynb` | 10K × 384 sentence embedding vectors |
| `data/processed/tfidf_vectorizer.pkl` | `vectorization.ipynb` | TF-IDF vocabulary (500 words) |
| `data/processed/tfidf_matrix.pkl` | `vectorization.ipynb` | 10K × 500 TF-IDF scores |

**If any of these files are missing**, go back and run the previous notebooks first.

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
Explain the goal: automatically group 10,000 complaints into meaningful clusters so you can identify root-cause defect patterns.

Mention the three-step approach:
1. KMeans Elbow Method → find how many clusters naturally exist
2. DBSCAN → perform the actual clustering
3. t-SNE → visualize the clusters in 2D

---

### 💻 Cell 2 — Imports & Load Data

**What to do:**
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import pickle
import json
import os
import time

from sklearn.cluster import KMeans, DBSCAN
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors

sns.set_theme(style="whitegrid")

df = pd.read_csv("data/processed/tickets_cleaned.csv")
embeddings = np.load("data/processed/embeddings.npy")

with open("data/processed/tfidf_vectorizer.pkl", "rb") as f:
    tfidf_vectorizer = pickle.load(f)
with open("data/processed/tfidf_matrix.pkl", "rb") as f:
    tfidf_matrix = pickle.load(f)

print(f"✅ Loaded {len(df)} tickets, embeddings {embeddings.shape}")
```

**Why load TF-IDF in a clustering notebook?**
Because after DBSCAN groups complaints, we use TF-IDF to extract the **top keywords** per cluster. TF-IDF tells us "what words define this group" → gives each cluster a readable label.

---

### 📘 Cell 3 — Elbow Method Explanation Markdown

**What to write:**
Explain the Elbow Method:

**The problem:** KMeans needs you to specify K (number of clusters). But you don't know K.

**The solution:** Try K=2, 3, 4, ... 20. For each:
- Measure **inertia** = sum of distances from each point to its cluster center. Lower = tighter clusters.
- Measure **silhouette score** = how well-separated clusters are. Higher = better (max = 1.0).

Plot both. The "elbow" (where improvements flatten out) = optimal K.

**Real-world analogy:** You're sorting books into shelves.
- 1 shelf = everything mixed together (terrible)
- 50 shelves = every book has its own shelf (overkill, no generalization)
- 8-12 shelves = sweet spot where similar books are grouped naturally

---

### 💻 Cell 4 — Elbow Method + Silhouette Analysis

**What to do:**
```python
# Step 1: Reduce dimensions for speed (384 → 50)
pca_50 = PCA(n_components=50, random_state=42)
embeddings_reduced = pca_50.fit_transform(embeddings)
print(f"PCA: {embeddings.shape[1]}D → {embeddings_reduced.shape[1]}D")
print(f"Variance preserved: {pca_50.explained_variance_ratio_.sum()*100:.1f}%")

# Step 2: Run KMeans for K=2 to K=20
K_range = range(2, 21)
inertias = []
silhouette_scores_list = []

for k in K_range:
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = kmeans.fit_predict(embeddings_reduced)
    inertias.append(kmeans.inertia_)
    sil = silhouette_score(embeddings_reduced, labels, sample_size=2000, random_state=42)
    silhouette_scores_list.append(sil)
    print(f"   K={k:2d}: Inertia={kmeans.inertia_:,.0f}  Silhouette={sil:.3f}")

# Step 3: Plot
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 5))

ax1.plot(K_range, inertias, "bo-", linewidth=2)
ax1.set_title("Elbow Method", fontsize=14, fontweight="bold")
ax1.set_xlabel("K")
ax1.set_ylabel("Inertia")

ax2.plot(K_range, silhouette_scores_list, "rs-", linewidth=2)
ax2.set_title("Silhouette Score", fontsize=14, fontweight="bold")
ax2.set_xlabel("K")
ax2.set_ylabel("Score (higher=better)")

best_k = list(K_range)[np.argmax(silhouette_scores_list)]
ax2.axvline(x=best_k, color="green", linestyle="--", label=f"Best K={best_k}")
ax2.legend()

plt.tight_layout()
plt.show()
print(f"\n⭐ Recommended K = {best_k}")
```

**Why PCA to 50 dimensions first?**
KMeans on 384 dimensions with K=2..20 would take 5+ minutes. Reducing to 50 dims preserves 95%+ of the information and makes it run in <30 seconds. This is a standard trick.

**What `n_init=10` means:**
KMeans starts with random cluster centers. Different starting positions give different results. `n_init=10` runs KMeans 10 times with different random starts and keeps the best result. This prevents getting a bad result from an unlucky initialization.

**What `sample_size=2000` means in silhouette_score:**
Computing silhouette for all 10,000 points is slow. Sampling 2,000 gives a very accurate estimate much faster.

**📊 Charts: Elbow Plot + Silhouette Plot**

**How to read the Elbow Plot:**
```
Inertia
  |  \
  |   \
  |    \_________   ← ELBOW HERE (K=8 in this example)
  |          -----
  |________________
       K=2  ...  K=20
```
The curve drops sharply at first (adding clusters helps a lot), then flattens (adding more clusters doesn't help much). The bend = optimal K.

**How to read the Silhouette Plot:**
- Peak = best K
- Score > 0.5 = strong clusters
- Score 0.25-0.5 = reasonable clusters  
- Score < 0.25 = data doesn't cluster cleanly with KMeans (try DBSCAN)

**What to infer:**
- Note the best K value — you'll compare it against DBSCAN's result
- If silhouette is low (<0.2), don't worry — text data often has soft boundaries between clusters. DBSCAN handles this better.

---

### 📘 Cell 5 — k-Distance Plot Explanation Markdown

**What to write:**
Explain that DBSCAN needs an `eps` parameter (neighborhood radius). The **k-distance plot** is the scientific way to find the right eps — no guessing!

How it works:
1. For each of the 10,000 complaints, calculate the distance to its 10th nearest neighbor
2. Sort these distances from smallest to largest
3. Plot them
4. The "elbow" of the curve = optimal eps

Flat part = points inside dense clusters (close neighbors)  
Steep part at the end = outliers (far from everything)  
Transition = optimal eps

---

### 💻 Cell 6 — k-Distance Plot

**What to do:**
```python
k = 10  # Using min_samples=10, so check 10th neighbor distance
nn = NearestNeighbors(n_neighbors=k, metric="cosine")
nn.fit(embeddings)
distances, _ = nn.kneighbors(embeddings)

k_distances = np.sort(distances[:, k-1])

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(k_distances, color="steelblue", linewidth=1.5)
ax.set_title("k-Distance Plot — Finding DBSCAN eps", fontsize=14, fontweight="bold")
ax.set_xlabel("Points (sorted by distance)")
ax.set_ylabel(f"Distance to {k}th Nearest Neighbor")

for eps_val, color in [(0.4, "red"), (0.5, "orange"), (0.6, "green"), (0.7, "purple")]:
    ax.axhline(y=eps_val, color=color, linestyle="--", alpha=0.4, label=f"eps={eps_val}")
ax.legend()
plt.tight_layout()
plt.show()
```

**Why `metric="cosine"`?**
Our embeddings are normalized. Cosine distance measures the angle between vectors — it captures meaning similarity regardless of magnitude. Euclidean distance in 384 dimensions suffers from the "curse of dimensionality" — all distances become similar. Cosine distance doesn't have this problem.

**📊 Chart: k-Distance Plot**

**How to read it:**
```
Distance
  |                    /  ← steep = outliers
  |                   /
  |              ____/   ← ELBOW = optimal eps
  |    _________/
  |___/                  ← flat = points inside clusters
  |________________________
       Points (sorted)
```

**How to pick eps:**
- Look at the elbow
- Pick the y-value at the elbow point
- Example: if the elbow is at y=0.55, use `eps=0.55`
- If unsure, try 2-3 values (0.4, 0.5, 0.6) and compare results

---

### 📘 Cell 7 — DBSCAN Explanation Markdown

**What to write:**
Explain DBSCAN in plain English:

**How DBSCAN works (party analogy):**
1. You're at a party with 10,000 people
2. `eps` = how far you can reach to shake hands (e.g., 2 meters)
3. `min_samples` = minimum group size to be called a "conversation circle" (e.g., 10 people)
4. Pick any person. If 10+ people are within 2 meters → this is a "core person" → start a cluster
5. Add all 10 neighbors to the cluster. Then check THEIR 2-meter radius. Keep expanding.
6. When no more people are reachable → cluster is complete. Move to an unlabeled person.
7. People who aren't within 2 meters of any group of 10 = **outliers** (label = -1)

---

### 💻 Cell 8 — Run DBSCAN

**What to do:**
```python
# ==========================================
# ADJUST THESE BASED ON YOUR k-DISTANCE PLOT
# ==========================================
EPS_VALUE = 0.5        # ← Read from k-distance plot elbow
MIN_SAMPLES = 10       # ← Minimum cluster size

dbscan = DBSCAN(eps=EPS_VALUE, min_samples=MIN_SAMPLES, metric="cosine")
cluster_labels = dbscan.fit_predict(embeddings)

n_clusters = len(set(cluster_labels) - {-1})
n_noise = (cluster_labels == -1).sum()

print(f"Clusters: {n_clusters}")
print(f"Noise: {n_noise} ({n_noise/len(df)*100:.1f}%)")

for label in sorted(set(cluster_labels)):
    count = (cluster_labels == label).sum()
    tag = "Noise" if label == -1 else f"Cluster {label}"
    print(f"   {tag}: {count} tickets ({count/len(df)*100:.1f}%)")

df["cluster"] = cluster_labels
```

**What good results look like:**

| Metric | Good | Problematic |
|---|---|---|
| Number of clusters | 5-20 | <3 (eps too big) or >50 (eps too small) |
| Noise % | 5-20% | >50% (eps too small or min_samples too high) |
| Largest cluster | <40% of total | >60% (eps too big — everything merging into one blob) |
| Smallest cluster | >15 tickets | <5 tickets (min_samples too low) |

**Troubleshooting:**

| Problem | Cause | Fix |
|---|---|---|
| Only 1-2 clusters | eps too large | Decrease eps by 0.1 |
| 50+ clusters | eps too small | Increase eps by 0.1 |
| 80% noise | eps too small or min_samples too high | Decrease both |
| One giant cluster (>5000 tickets) | eps too large | Decrease eps by 0.05-0.1 |

**Interview tip:** "I used the k-distance plot to empirically determine the DBSCAN eps parameter rather than guessing, and validated the results by checking cluster coherence through keyword analysis."

---

### 📘 Cell 9 — Keyword Extraction Explanation Markdown

**What to write:**
Now that we have clusters, we need to **label** them. What is Cluster 0 about? What is Cluster 3 about?

We use TF-IDF to answer this:
1. Take all complaints in Cluster 3
2. Average their TF-IDF vectors
3. The words with the highest average score = the defining keywords of that cluster

This is why we saved the TF-IDF matrix in the vectorization notebook!

---

### 💻 Cell 10 — Extract Top Keywords per Cluster

**What to do:**
```python
def get_cluster_keywords(cluster_id, n_keywords=10):
    """Get the top TF-IDF keywords for a specific cluster."""
    cluster_indices = df[df["cluster"] == cluster_id].index.tolist()
    cluster_tfidf = tfidf_matrix[cluster_indices]
    mean_scores = cluster_tfidf.mean(axis=0).A1
    feature_names = tfidf_vectorizer.get_feature_names_out()
    top_indices = mean_scores.argsort()[-n_keywords:][::-1]
    return [(feature_names[i], round(float(mean_scores[i]), 4)) for i in top_indices]

print("🏷️ Cluster Profiles:\n")
for cid in sorted(set(cluster_labels) - {-1}):
    count = (cluster_labels == cid).sum()
    keywords = get_cluster_keywords(cid)
    cluster_data = df[df["cluster"] == cid]
    
    print(f"  Cluster {cid} ({count} tickets):")
    print(f"    Keywords:  {', '.join([w for w, s in keywords[:5]])}")
    print(f"    Product:   {cluster_data['product_name'].mode().iloc[0]}")
    print(f"    Component: {cluster_data['component'].mode().iloc[0]}")
    print(f"    Severity:  {cluster_data['severity'].mode().iloc[0]}")
    print()
```

**What `.A1` does:**
`tfidf_matrix` is a sparse matrix (from scipy). `.mean(axis=0)` returns a `matrix` object. `.A1` converts it to a flat 1D numpy array. Without `.A1`, the `argsort()` would fail.

**What `.mode().iloc[0]` does:**
`.mode()` finds the most common value. `.iloc[0]` gets the first one (in case of ties).

**What to infer:**
Each cluster should have a clear "identity":
```
Cluster 0 (342 tickets):
  Keywords: compressor, noise, cooling, temperature, refrigerator
  Product:  CoolBreeze C300
  Component: Compressor
  Severity: Medium

Cluster 1 (289 tickets):
  Keywords: motor, drum, noise, spin, rattle
  Product:  SmartWash S200
  Component: Motor
  Severity: Low
```

If keywords don't make sense or are random → your eps is wrong and clusters aren't coherent. Go back and adjust.

---

### 📘 Cell 11 — t-SNE Explanation Markdown

**What to write:**
Explain t-SNE:

**t-SNE** (t-distributed Stochastic Neighbor Embedding) reduces 384 dimensions → 2 dimensions for visualization.

**Why t-SNE instead of PCA?**
- PCA preserves **global** distances (far things stay far)
- t-SNE preserves **local** neighborhoods (neighbors stay neighbors)
- For cluster visualization, we care about "which points are near each other" → t-SNE wins

**Caveat:** t-SNE is for visualization ONLY. The distances in the t-SNE plot are NOT proportional to real distances. You cannot use t-SNE coordinates for any downstream ML.

**Time warning:** t-SNE takes 30-60 seconds for 10,000 points. Be patient.

---

### 💻 Cell 12 — t-SNE Visualization

**What to do:**
```python
tsne = TSNE(n_components=2, perplexity=30, random_state=42, n_iter=1000, learning_rate="auto")
tsne_coords = tsne.fit_transform(embeddings)

fig, ax = plt.subplots(figsize=(14, 10))

unique_clusters = sorted(set(cluster_labels) - {-1})
colors = plt.cm.tab20(np.linspace(0, 1, max(len(unique_clusters), 1)))

# Plot noise first (gray)
noise_mask = cluster_labels == -1
if noise_mask.any():
    ax.scatter(tsne_coords[noise_mask, 0], tsne_coords[noise_mask, 1],
              c="lightgray", s=5, alpha=0.3, label=f"Noise ({noise_mask.sum()})")

# Plot each cluster
for cid, color in zip(unique_clusters, colors):
    mask = cluster_labels == cid
    keywords = get_cluster_keywords(cid, 3)
    label = f"C{cid}: {', '.join([w for w,s in keywords])} ({mask.sum()})"
    ax.scatter(tsne_coords[mask, 0], tsne_coords[mask, 1],
              c=[color], s=15, alpha=0.5, label=label)

ax.set_title("t-SNE — Complaint Clusters", fontsize=16, fontweight="bold")
ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=8, markerscale=2)
plt.tight_layout()
plt.show()
```

**📊 Chart: t-SNE 2D Scatter Plot — Colored by Cluster**

**What to look for:**
- **Distinct blobs of same color** = clusters are well-separated ✅
- **Mixed/overlapping colors** = some complaints are ambiguous (normal)
- **Gray scattered everywhere** = noise points that don't fit any cluster
- **One giant blob** = eps was too large → re-run DBSCAN with smaller eps

**What `perplexity=30` means:**
How many neighbors to consider. Think of it as "how many nearest friends does each point look at."
- Low perplexity (5) = very local view, tiny tight clusters
- High perplexity (50) = broader view, clusters merge more
- 30 = default, works well for most datasets

---

### 💻 Cell 13 — Cluster Size Bar Chart

**What to do:**
```python
cluster_sizes = df[df["cluster"] != -1]["cluster"].value_counts().sort_index()

fig, ax = plt.subplots(figsize=(12, 5))
bars = ax.bar(cluster_sizes.index.astype(str), cluster_sizes.values,
             color="steelblue", edgecolor="black", linewidth=0.3)

for bar, val in zip(bars, cluster_sizes.values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
           str(val), ha="center", fontweight="bold")

ax.set_title(f"Cluster Sizes ({len(cluster_sizes)} clusters)", fontsize=14, fontweight="bold")
ax.set_xlabel("Cluster ID")
ax.set_ylabel("Number of Tickets")
plt.tight_layout()
plt.show()
```

**What to infer:**
- Balanced cluster sizes (200-500 each) = natural groupings
- One very large cluster (>3000) = probably needs sub-clustering with smaller eps
- Many tiny clusters (<20) = min_samples is too low

---

### 💻 Cell 14 — Save Clustering Results

**What to do:**
```python
# Save clustered tickets
df.to_csv("data/processed/clustered_tickets.csv", index=False)

# Save t-SNE coordinates
np.save("data/processed/tsne_coords.npy", tsne_coords)

# Save cluster metadata (for Claude + dashboard)
cluster_meta = []
for cid in sorted(set(cluster_labels) - {-1}):
    cluster_data = df[df["cluster"] == cid]
    keywords = get_cluster_keywords(cid, 10)
    cluster_meta.append({
        "cluster_id": int(cid),
        "ticket_count": int(len(cluster_data)),
        "top_keywords": [w for w, s in keywords],
        "top_product": str(cluster_data["product_name"].mode().iloc[0]),
        "top_component": str(cluster_data["component"].mode().iloc[0]),
        "severity_distribution": {str(k): int(v) for k, v in cluster_data["severity"].value_counts().items()},
    })

with open("data/processed/cluster_metadata.json", "w") as f:
    json.dump(cluster_meta, f, indent=2)

print(f"✅ Saved clustered_tickets.csv, tsne_coords.npy, cluster_metadata.json")
```

**What you're saving:**

| File | Purpose | Used By |
|---|---|---|
| `clustered_tickets.csv` | Original data + `cluster` column | Claude integration, dashboard |
| `tsne_coords.npy` | 2D coordinates for scatter plot | Dashboard (interactive Plotly scatter) |
| `cluster_metadata.json` | Keywords, product, severity per cluster | Claude summarization prompts |

---

## 🔗 How Clustering Connects to Next Steps

| Clustering Output | Who Uses It | How |
|---|---|---|
| `cluster_metadata.json` | Claude Integration | Claude reads keywords + stats → generates human-readable summary |
| `clustered_tickets.csv` | Claude Integration | Claude reads sample tickets from each cluster for root-cause analysis |
| `tsne_coords.npy` | Dashboard | Interactive scatter plot where clicking a cluster shows its summary |
| Cluster labels on tickets | Anomaly Detection | Can detect "Cluster 3 tickets spiked on June 15" |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Running DBSCAN on raw text (not embeddings) | Crashes — DBSCAN needs numeric input | Always use `embeddings.npy` |
| Using `metric="euclidean"` with normalized embeddings | Euclidean distance in 384D is unreliable | Use `metric="cosine"` |
| Guessing eps without k-distance plot | Wasted time trying random values | Always plot k-distance first |
| Saving cluster_labels without adding to df | Lose the mapping between tickets and clusters | Always do `df["cluster"] = cluster_labels` |
| Not saving cluster_metadata.json | Claude integration can't access cluster info | Always save the JSON |
