# Phase 5 Tutorial — Auto-Grouping Issues: Clustering

**Part of Master Plan v2 — Phase 5 (Weeks 10–11)**

---

## What you will achieve

By the end of this guide you will:

- Understand what clustering is and why it needs no labels.
- Run **KMeans** on your complaint embeddings — and personally watch its core flaw: you must guess the number of clusters.
- Run **DBSCAN / HDBSCAN** — which finds the number of clusters itself and allows "noise" points.
- Evaluate clusters two ways: the **silhouette score** AND the underrated skill of **manually reading and naming clusters**.
- Ship `src/ml/clustering.py` plus a **cluster report**: for each cluster — its size, top terms, 3 example complaints, and a hand-written name like *"Rear camera failure in cold weather"*.

This phase turns 50,000 anonymous complaints into a readable map of a vehicle's defect landscape.

---

## Why this matters

Phase 3 told you *when* something spiked. Phase 4 let you find complaints similar to one you already have. But a quality engineer's real question is bigger: **"What are ALL the problems people are reporting about this vehicle, grouped by underlying issue?"**

Nobody can read 50,000 complaints. Clustering lets the complaints organize themselves into piles of "same underlying issue". Each pile is a potential defect investigation: one pile is battery fires, another is a rear camera going black, another is a door latch failing in winter. This is the "Investigate Root Cause" pillar of the business story — and the input that Phase 8's AI analyst will write reports about.

**Interview value:** "Why DBSCAN over KMeans?" is a classic question. Most candidates answer from a textbook. You will answer from experience, because you will personally watch KMeans force unrelated complaints into the same pile, and watch HDBSCAN refuse to do that. The cluster naming exercise also trains the skill interviewers rarely test but every real ML job needs: looking at model output and judging if it makes sense.

---

## Concepts explained simply

### What is a cluster?

A group of data points that are close to each other and far from everything else. In our case, "close" means close in embedding space — and we know from Phase 4 that close in embedding space means *similar in meaning*. So a cluster of complaint embeddings is a pile of complaints describing roughly the same problem.

Analogy: dump 1,000 mixed LEGO pieces on a table and ask a child to sort them. They will make piles — red bricks, wheels, little people — without anyone telling them which piles should exist. That's clustering: grouping by similarity, no labels, no answer key. It is **unsupervised learning**, same family as Phase 3.

### What is KMeans?

The simplest clustering algorithm. You tell it: "make exactly K piles." It then:

1. Places K random "pile centers" in the space.
2. Assigns every point to its nearest center.
3. Moves each center to the middle of its assigned points.
4. Repeats steps 2–3 until nothing moves.

Its two flaws, which you will see with your own eyes:

- **You must guess K.** Is your vehicle's defect landscape 5 issues? 12? 40? You don't know — that's literally what you're trying to discover. Guess wrong and the piles are wrong.
- **Every point MUST join a pile.** A one-of-a-kind complaint ("a deer broke my mirror") gets shoved into whatever pile is nearest, polluting it.

### What is density? What is DBSCAN?

Density = how tightly packed points are in a region. DBSCAN ("Density-Based Spatial Clustering of Applications with Noise") defines a cluster as a **crowded region**: anywhere many points sit close together. Sparse areas between crowds are not clusters — points there are labeled **noise** (cluster `-1`).

Analogy: a satellite photo of Earth at night. Cities are bright dense patches of light — those are clusters. Scattered single lights in the countryside are noise. Nobody told the satellite how many cities exist; the density pattern reveals it.

Two big wins over KMeans:

1. **It finds the number of clusters itself.**
2. **It is allowed to say "this point belongs to nothing."** Real complaint data is full of one-off weirdness; a model that can say "noise" is more honest.

### What is HDBSCAN?

"Hierarchical DBSCAN" — a smarter DBSCAN that handles clusters of *varying* density (a huge dense pile of battery complaints AND a small loose pile of door-latch complaints in the same dataset). Classic DBSCAN uses one fixed density threshold (`eps`) for everything, which is hard to tune. HDBSCAN's main knob is much friendlier: `min_cluster_size` — "don't call anything a cluster unless it has at least N members." Modern scikit-learn ships it as `sklearn.cluster.HDBSCAN`, so no extra install. We will use HDBSCAN as our main tool and explain DBSCAN as the idea behind it.

### What is the silhouette score?

A number from −1 to 1 measuring how well-separated clusters are. For each point it asks: "How close are you to your own cluster mates, versus to the nearest *other* cluster?"

- **Near 1:** snug inside your own cluster, far from others. Great.
- **Near 0:** sitting on the border between two clusters. Ambiguous.
- **Negative:** closer to another cluster than your own. You're probably in the wrong pile.

Analogy: a school-canteen seating chart. Good clustering = friend groups at separate tables. Silhouette ≈ "is each student sitting closer to their own friends than to the next table?" Important honesty note: silhouette measures *geometry*, not *meaning*. A clustering can score well and still be useless to a human. That is exactly why the second evaluation method — reading the clusters yourself — is not optional.

### What are "top terms" (and why c-TF-IDF-style counting)?

To label a pile quickly, look at which words appear unusually often *inside* the pile compared to everywhere else. We reuse Phase 4's TF-IDF idea, but on whole clusters: treat each cluster's combined text as one document. The highest-weight words become the cluster's "top terms" — your first hint at what the pile is about, before you read examples.

---

## Step-by-step walkthrough

Plan: Day 1 — KMeans and its flaw. Day 2 — HDBSCAN. Day 3 — evaluation (silhouette + reading). Day 4 — the clustering module and the named cluster report.

Prerequisite check — Phase 4's embeddings must exist:

```sh
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
ls -lh data/complaint_embeddings.npy data/complaint_ids.parquet
```

If those files are missing, go back to Phase 4 and run `python -m src.ml.embeddings build`.

### Day 1 — KMeans first, and watch the flaw

Create `scratch_kmeans.py`:

```python
# scratch_kmeans.py — KMeans on complaint embeddings, one vehicle
import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

# Load the embeddings and IDs saved in Phase 4 (same order guarantee).
emb = np.load("data/complaint_embeddings.npy")
ids = pd.read_parquet("data/complaint_ids.parquet")

# Get complaint details, then keep ONE vehicle to make piles readable.
con = duckdb.connect("data/nhtsa.duckdb")
details = con.execute("""
    SELECT odi_number, make, model, component, summary
    FROM complaints
    WHERE summary IS NOT NULL AND LENGTH(summary) > 20
    ORDER BY odi_number
""").fetchdf()
con.close()

mask = (details["make"] == "CHEVROLET").to_numpy()   # boolean filter, same length as emb
X = emb[mask]                                        # embeddings for this vehicle only
df = details[mask].reset_index(drop=True)            # matching complaint rows
print(f"Clustering {len(df)} complaints")

K = 8                                                # <-- a pure GUESS. That's the flaw.
km = KMeans(n_clusters=K, n_init=10, random_state=42)  # n_init: 10 restarts, keep best
df["cluster"] = km.fit_predict(X)                    # assign every complaint to a pile

# Print 3 random examples per pile so we can judge with our eyes.
for c in range(K):
    sub = df[df["cluster"] == c]
    print(f"\n=== Cluster {c} ({len(sub)} complaints) ===")
    for s in sub["summary"].sample(min(3, len(sub)), random_state=1):
        print("  -", s[:140])
```

```sh
python scratch_kmeans.py
```

**Expected output:** 8 piles with examples. Some will look clean (a clear "battery fire" pile). Others will be obvious mush — brake complaints mixed with steering mixed with electrical. Now do the experiment that turns this into an interview story: run it with `K = 4`, then `K = 20`. Watch real issues get merged at K=4 and one issue get shredded across several piles at K=20. **There is no way to know the right K in advance — that's the flaw, witnessed personally.** Also notice: every weird one-off complaint got forced into *some* pile, polluting it.

**If something goes wrong:**

- `mask` length mismatch (`IndexError: boolean index did not match`) — your `details` query must use the *exact* same filter and `ORDER BY odi_number` as Phase 4's `load_complaints()`, or rows won't line up. Compare the two queries character by character.
- KMeans slow — fine for tens of thousands of rows; if you have hundreds of thousands, cluster one make/model at a time (you should anyway, for readability).

### Day 2 — HDBSCAN: the count finds itself

Create `scratch_hdbscan.py`:

```python
# scratch_hdbscan.py — HDBSCAN on the same embeddings
import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN   # built into modern scikit-learn

emb = np.load("data/complaint_embeddings.npy")
ids = pd.read_parquet("data/complaint_ids.parquet")

con = duckdb.connect("data/nhtsa.duckdb")
details = con.execute("""
    SELECT odi_number, make, model, component, summary
    FROM complaints
    WHERE summary IS NOT NULL AND LENGTH(summary) > 20
    ORDER BY odi_number
""").fetchdf()
con.close()

mask = (details["make"] == "CHEVROLET").to_numpy()
X = emb[mask]
df = details[mask].reset_index(drop=True)

model = HDBSCAN(
    min_cluster_size=25,     # a real defect pattern should have at least ~25 complaints
    min_samples=5,           # how conservative "dense" is (higher = more points called noise)
    metric="euclidean",      # on normalized embeddings, euclidean ranks like cosine
)
df["cluster"] = model.fit_predict(X)   # labels: 0,1,2,... and -1 for noise

n_clusters = df["cluster"].max() + 1                  # clusters are numbered from 0
n_noise = (df["cluster"] == -1).sum()
print(f"HDBSCAN found {n_clusters} clusters on its own")
print(f"Noise points: {n_noise} ({n_noise/len(df):.0%}) — complaints in no pile")
print("\nCluster sizes:")
print(df[df["cluster"] >= 0]["cluster"].value_counts().head(15))

# Eyeball the 3 biggest clusters.
for c in df[df["cluster"] >= 0]["cluster"].value_counts().head(3).index:
    sub = df[df["cluster"] == c]
    print(f"\n=== Cluster {c} ({len(sub)}) ===")
    for s in sub["summary"].sample(3, random_state=1):
        print("  -", s[:140])
```

```sh
python scratch_hdbscan.py
```

**Expected output:** something like `HDBSCAN found 14 clusters on its own` — *you never told it 14* — plus a noise percentage, often 20–50% on messy complaint text. Don't panic about the noise number: complaints are rambling and many genuinely match no pattern. The clusters that remain are usually much purer than KMeans piles. Read the 3 biggest: they should each clearly be about one thing.

A note on `metric`: because Phase 4 saved **normalized** embeddings (length 1), euclidean distance and cosine distance produce the same neighbor rankings — so plain `euclidean` is correct and fast here. That's a detail worth remembering for interviews.

**If something goes wrong:**

- `ImportError: cannot import name 'HDBSCAN'` — scikit-learn too old (needs ≥ 1.3). Run `pip install -U scikit-learn`. (Alternative: `pip install hdbscan` and `from hdbscan import HDBSCAN` — same idea, same parameters.)
- *Everything is noise (90%+)* — `min_cluster_size` too big for your data volume; try 10–15. Or you clustered all 5 vehicles together — cluster per make for tighter piles.
- *One giant cluster swallowing half the data* — raise `min_samples` (try 10–15) to demand stricter density.

### Day 3 — Evaluate: silhouette score AND your own eyes

Create `scratch_eval.py`:

```python
# scratch_eval.py — compare KMeans vs HDBSCAN with silhouette + manual reading
import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, HDBSCAN
from sklearn.metrics import silhouette_score

emb = np.load("data/complaint_embeddings.npy")
con = duckdb.connect("data/nhtsa.duckdb")
details = con.execute("""
    SELECT odi_number, make, summary FROM complaints
    WHERE summary IS NOT NULL AND LENGTH(summary) > 20
    ORDER BY odi_number
""").fetchdf()
con.close()
mask = (details["make"] == "CHEVROLET").to_numpy()
X = emb[mask]

# --- KMeans at a few K values ---
for k in [4, 8, 12, 20]:
    labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)
    # silhouette_score: mean over all points, -1 (bad) to 1 (good)
    print(f"KMeans K={k:>2}: silhouette = {silhouette_score(X, labels):.3f}")

# --- HDBSCAN ---
labels = HDBSCAN(min_cluster_size=25, min_samples=5).fit_predict(X)
keep = labels >= 0                       # silhouette is undefined for noise points,
                                         # so score only the clustered points
print(f"HDBSCAN ({labels.max()+1} clusters, "
      f"{(~keep).mean():.0%} noise): "
      f"silhouette = {silhouette_score(X[keep], labels[keep]):.3f}")
```

```sh
python scratch_eval.py
```

**Expected output:** all silhouette numbers will look unimpressive (often 0.02–0.15). Text embedding clusters overlap softly — that's normal, not failure. HDBSCAN's score on its kept points is usually noticeably higher than KMeans', partly because it was allowed to discard the in-between points as noise. Two honest lessons to write down:

1. Comparing HDBSCAN's silhouette to KMeans' is slightly unfair (HDBSCAN dropped its hardest points). Say this out loud in interviews — honesty about evaluation is rare and valued.
2. **Silhouette ranks options; it cannot tell you a clustering is *useful*.** Only reading can.

So now read. Pick HDBSCAN's 5 biggest clusters and read 10 complaints from each (not 3 — ten). For each, write one candidate name in a notes file. If you can't name a cluster after 10 examples, it isn't a real cluster — that judgment is the skill this day trains.

### Day 4 — The module and the named cluster report

Create `src/ml/clustering.py`:

```python
"""Phase 5 — cluster complaints into defect groups and write a report.

Run:   python -m src.ml.clustering --make CHEVROLET
Then:  open the generated cluster_report_CHEVROLET.md, read each cluster,
       and replace every name_me placeholder with a human-written name.
"""
import argparse
import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score

DB_PATH = "data/nhtsa.duckdb"
EMB_PATH = "data/complaint_embeddings.npy"


def load(make: str):
    """Embeddings + matching complaint rows for one make (Phase 4 order)."""
    emb = np.load(EMB_PATH)
    con = duckdb.connect(DB_PATH, read_only=True)
    details = con.execute("""
        SELECT odi_number, make, model, model_year, component, summary
        FROM complaints
        WHERE summary IS NOT NULL AND LENGTH(summary) > 20
        ORDER BY odi_number          -- MUST match embeddings.py exactly
    """).fetchdf()
    con.close()
    mask = (details["make"] == make).to_numpy()
    return emb[mask], details[mask].reset_index(drop=True)


def cluster(X: np.ndarray, min_cluster_size: int = 25) -> np.ndarray:
    """HDBSCAN labels: 0..N-1 for clusters, -1 for noise."""
    return HDBSCAN(min_cluster_size=min_cluster_size,
                   min_samples=5).fit_predict(X)


def top_terms(df: pd.DataFrame, labels: np.ndarray, n_terms: int = 8) -> dict:
    """Most distinctive words per cluster (cluster-level TF-IDF).

    Trick: join each cluster's text into ONE document, then TF-IDF across
    these cluster-documents. High-weight words are frequent in this cluster
    but rare in others — exactly what a label hint should be."""
    cluster_ids = sorted(set(labels) - {-1})
    docs = [" ".join(df.loc[labels == c, "summary"]) for c in cluster_ids]
    vec = TfidfVectorizer(max_features=20000, stop_words="english")
    tf = vec.fit_transform(docs)
    words = np.array(vec.get_feature_names_out())
    out = {}
    for i, c in enumerate(cluster_ids):
        row = tf[i].toarray()[0]               # TF-IDF weights for this cluster-doc
        out[c] = words[row.argsort()[::-1][:n_terms]].tolist()
    return out


def write_report(df, labels, X, make: str, path: str) -> None:
    """Markdown report: size, top terms, 3 examples per cluster + name slot."""
    terms = top_terms(df, labels)
    keep = labels >= 0
    sil = silhouette_score(X[keep], labels[keep]) if keep.sum() > 1 else float("nan")
    sizes = pd.Series(labels[keep]).value_counts()    # biggest clusters first

    lines = [f"# Cluster report — {make}", ""]
    lines += [f"- Complaints clustered: {keep.sum()} "
              f"({(~keep).mean():.0%} noise, left unassigned)",
              f"- Clusters found by HDBSCAN: {len(sizes)}",
              f"- Silhouette (clustered points only): {sil:.3f}", ""]
    for c in sizes.index:
        sub = df[labels == c]
        lines += [f"## Cluster {c} — name_me  <!-- write a human name here -->", ""]
        lines += [f"**Size:** {len(sub)} complaints",
                  f"**Top terms:** {', '.join(terms[c])}", "", "**Examples:**", ""]
        for s in sub["summary"].sample(min(3, len(sub)), random_state=1):
            lines.append(f"> {s[:300]}")
            lines.append("")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print(f"Report -> {path}  (now READ it and replace every name_me)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--make", default="CHEVROLET")
    p.add_argument("--min-cluster-size", type=int, default=25)
    args = p.parse_args()

    X, df = load(args.make)
    print(f"Clustering {len(df)} {args.make} complaints ...")
    labels = cluster(X, args.min_cluster_size)
    print(f"Found {labels.max() + 1} clusters, "
          f"{(labels == -1).mean():.0%} noise")
    write_report(df, labels, X, args.make,
                 f"cluster_report_{args.make}.md")


if __name__ == "__main__":
    main()
```

Run it:

```sh
python -m src.ml.clustering --make CHEVROLET
open cluster_report_CHEVROLET.md
```

**Expected output:** a markdown report with one section per cluster: size, top terms (e.g. `battery, fire, charge, bolt, parked, flames, recall, garage`), and 3 quoted examples. Every cluster title says `name_me`.

**Now the most important 90 minutes of the phase:** read each cluster and replace each `name_me` with a specific, human name. Rules for good names:

- Name the **component + failure mode + condition** when visible: *"Rear camera display goes black in cold weather"*, not *"camera issues"*.
- If two clusters deserve the same name, note it — they may be one issue split by phrasing.
- If a cluster resists naming after 10 examples, label it honestly: *"Mixed / unclear — likely over-merged"*.

Repeat for at least 2 makes, then clean up:

```sh
python -m src.ml.clustering --make HYUNDAI
rm scratch_kmeans.py scratch_hdbscan.py scratch_eval.py
```

**If something goes wrong:**

- `name_me` clusters all look like the same broad topic — your `min_cluster_size` is too small and one defect is fragmenting; raise it. Or too big and themes merged; lower it. Tuning this knob by reading output IS the work.
- Mask/embedding misalignment (nonsense examples under sensible top terms) — the `ORDER BY odi_number` + filter in `load()` must match `src/ml/embeddings.py` exactly. This is the #1 silent bug; check it first.
- `MemoryError` in `silhouette_score` on very large sets — sample: `silhouette_score(X[keep], labels[keep], sample_size=5000, random_state=42)`.

---

## Self-test checkpoint

**Q1. What is a cluster, in one sentence?**
A: A group of points that are close to each other and far from everything else — for us, a pile of complaints that describe the same underlying problem, found without any labels.

**Q2. What is KMeans' core flaw for this task?**
A: You must tell it the number of clusters in advance — but the number of distinct defect patterns is exactly the unknown we're trying to discover. Also, it forces every point into a cluster, so one-off complaints pollute real piles.

**Q3. How does DBSCAN/HDBSCAN decide what a cluster is?**
A: By density. A cluster is a region where points are tightly packed; sparse regions between crowds aren't clusters, and points there are labeled noise (-1). It never needs to be told the cluster count.

**Q4. Is 35% noise from HDBSCAN a failure?**
A: Not necessarily. Real complaint text is messy and many complaints genuinely match no recurring pattern. Saying "this belongs to nothing" is more honest than KMeans forcing it into the nearest pile. But if noise is 90%, the density settings are too strict.

**Q5. What does the silhouette score measure, and what does it NOT measure?**
A: It measures geometric separation — whether each point is closer to its own cluster than to the nearest other one (−1 to 1). It does NOT measure usefulness or meaning; a well-separated clustering can still be semantically useless. That's why manual reading is mandatory.

**Q6. Why is comparing HDBSCAN's silhouette directly to KMeans' slightly unfair?**
A: HDBSCAN gets to exclude its hardest, most ambiguous points as noise before scoring; KMeans must score every point. The comparison favors HDBSCAN by construction — acknowledge it.

**Q7. Why do we compute top terms per cluster with a TF-IDF-style weighting instead of raw word counts?**
A: Raw counts surface words common everywhere ("vehicle", "dealer"). TF-IDF across cluster-documents surfaces words frequent in *this* cluster but rare in others — the distinctive vocabulary that hints at the defect.

**Q8. Why must `clustering.py` use the exact same SQL filter and ORDER BY as `embeddings.py`?**
A: Because embeddings are matched to complaints purely by row position. Any difference in filtering or ordering silently attaches every vector to the wrong complaint — the model "works" but every result is garbage.

---

## Common beginner mistakes

1. **Row-order misalignment** between saved embeddings and freshly queried complaints. The silent killer. Same `WHERE`, same `ORDER BY odi_number`, always — and rebuild embeddings after re-ingesting.
2. **Judging clusters only by silhouette.** A 0.08 score made students delete good work; a 0.4 score made others ship nonsense. Read the clusters. The report, not the score, is the artifact.
3. **Clustering all 5 vehicles together** and getting clusters that mean "this is a Bolt" instead of "this is a battery fire". Vehicle identity dominates the embedding signal; cluster per make (or make+model) for defect-level piles.
4. **Treating noise points as an error to eliminate.** Tuning HDBSCAN until noise = 0% just recreates KMeans' force-everything flaw. Some noise is the feature working.
5. **Vague cluster names.** "Engine problems" tells an investigator nothing. "Engine stalls without warning at highway speed, restarts after sitting" starts an investigation. The name should let a stranger act.
6. **Endless K-tuning of KMeans instead of switching tools.** If you find yourself binary-searching K for hours, that *is* the lesson: the algorithm's assumption (known K, no noise) doesn't fit the problem. Move on, and tell that story in the interview.

---

## Definition of done

Matching the master plan's Phase 5 done-criteria:

- [ ] `src/ml/clustering.py` runs with one command and writes a markdown cluster report.
- [ ] You ran KMeans at several K values and can describe, from your own runs, what went wrong at low K and high K.
- [ ] HDBSCAN found a cluster count by itself, with a noise fraction you can explain.
- [ ] You computed silhouette scores for both and can state their numbers AND their limits.
- [ ] Every cluster in at least one report has a **hand-written name** — zero `name_me` left.
- [ ] Each cluster shows size, top terms, and 3 example complaints.
- [ ] **The stranger test:** someone who knows nothing about the project can read your report and understand the vehicle's defect landscape. (Actually hand it to someone.)
- [ ] Scratch files deleted; module and report committed to git.

---

## Interview checkpoint

**Q: "Why DBSCAN over KMeans?"**

Model answer: *"Because I personally watched KMeans fail at this task. I clustered NHTSA complaint embeddings with KMeans first — baseline before fancy — and hit both of its structural problems. First, K is a guess: at K=4 it merged brake failures with steering complaints; at K=20 it shredded the battery-fire issue across three piles; and the true number of defect patterns is exactly what I was trying to discover, so no K was defensible. Second, KMeans forces every point into a cluster, so one-off complaints polluted real piles. HDBSCAN fixed both: it defines clusters by density, so it found the cluster count itself, and it's allowed to label genuinely unmatched complaints as noise — about a third of mine, which is honest for messy consumer text. I evaluated with silhouette score, but the deciding evaluation was reading ten complaints per cluster and naming each one. If I can't name a cluster, it isn't real. The final artifact is a report where every cluster has a specific name like 'rear camera display goes black in cold weather' — something a quality engineer could act on."*

**Likely follow-up — "How did you pick min_cluster_size?"**: *"By reading output at several values. Too small fragmented single defects into shards; too large merged distinct themes. I settled on 25 — meaning a pattern needs at least ~25 complaints before I call it a defect signal — and I can re-justify that against backtest precision in Phase 7."*

---

## What's next

**Phase 6 → severity triage (classification)**: the complaints carry built-in crash/fire/injury labels — your first *supervised* learning, training a model to spot dangerous complaints so they jump the review queue.
