# Phase 4 Tutorial — Text → Numbers: Embeddings

**Part of Master Plan v2 — Phase 4 (Weeks 8–9)**

---

## What you will achieve

By the end of this guide you will:

- Understand how a computer can compare two sentences for *meaning*, not just shared words.
- Build a **TF-IDF** text representation with scikit-learn — and watch it fail on synonyms.
- Build **sentence embeddings** with the `all-MiniLM-L6-v2` model — and watch them succeed.
- Understand and compute **cosine similarity**.
- Ship `src/ml/embeddings.py` plus a **similarity search demo**: paste any complaint text, get the 10 most similar real complaints back.

The demo you build here is the single most impressive thing you can show a non-ML person so far. It feels like magic, and you will know exactly how it works.

---

## Why this matters

In Phase 3 you detected *when* something unusual happened. But the real information is locked inside free text: *"car shut off on highway"*, *"vehicle stalls while driving"*, *"engine died at 65 mph"*. Three different word choices. One terrifying defect.

A quality engineer at a manufacturer needs to answer: "How many other people reported this same problem?" If the computer can only match exact words, it will count these as three unrelated complaints, and the pattern stays hidden. Embeddings make "same meaning, different words" computable. That unlocks:

- **Similarity search** (this phase): find every complaint like this one.
- **Clustering** (Phase 5): let complaints group themselves into defect piles.
- **Grounded AI reports** (Phase 8): give the LLM the right evidence to cite.

**Interview value:** "What is an embedding?" is a guaranteed interview question in 2026. Most candidates recite a definition. You will open a terminal, paste "my car won't start", and show real NHTSA complaints about ignition failure ranked by similarity. A demo beats a definition every time.

---

## Concepts explained simply

### What is a vector?

Just a list of numbers: `[0.2, -1.3, 0.7]`. That's it. A vector with 2 numbers is a point on a flat map. A vector with 3 numbers is a point in a room. A vector with 384 numbers is a point in a 384-dimensional space — impossible to picture, but the math works exactly the same way.

### What is TF-IDF?

TF-IDF turns a document into a vector by **counting words, with smart weighting**:

- **TF (term frequency):** how often a word appears in *this* document. "Brake" appearing 3 times matters more than once.
- **IDF (inverse document frequency):** how *rare* the word is across *all* documents. "Brake" is informative; "the" and "vehicle" appear everywhere and get weighted toward zero.

Analogy: a librarian summarizing each book by its most *distinctive* words. Two complaints become "similar" when they share distinctive words.

Its fatal flaw: **TF-IDF only knows spelling, not meaning.** "Start" and "crank" are different strings, so to TF-IDF, "car won't start" and "vehicle fails to crank" share zero distinctive words — similarity ≈ 0. To a human, they obviously describe the same problem.

### What is an embedding?

An embedding is a vector produced by a neural network trained on huge amounts of text, designed so that **sentences with similar meaning get nearby vectors**.

The master plan's analogy is the one to memorize: **GPS coordinates for meaning**. A GPS coordinate is 2 numbers that place you on Earth; nearby places have nearby coordinates. An embedding is ~384 numbers that place a sentence in "meaning space"; sentences about the same thing land close together. *"Brakes grind when stopping"* and *"grinding noise during braking"* share few words — but they land at nearly the same coordinates, because the model learned from billions of sentences that these phrasings appear in the same contexts.

### What is `all-MiniLM-L6-v2`?

A small, free, pre-trained sentence-embedding model from the Sentence Transformers library. Input: a sentence. Output: 384 numbers. It runs fine on a laptop CPU — no GPU, no API key, no cost. "Pre-trained" means someone already did the expensive learning; you just use the result, like buying a dictionary instead of writing one.

### What is cosine similarity?

A score for **how much two vectors point in the same direction**, from -1 to 1:

- **1.0** — same direction: same meaning.
- **~0** — perpendicular: unrelated.
- **-1** — opposite directions (rare in practice for text).

Analogy: two people standing in a field, each pointing an arm. Same direction = same idea. Why direction and not distance? A long rambling complaint and a short one about the *same problem* differ in "loudness" (vector length) but not in direction. Cosine ignores loudness and compares only direction — exactly what we want.

One formula, for reference (you won't compute it by hand): `cos(A, B) = (A · B) / (|A| × |B|)` — the dot product divided by both lengths. sklearn does it in one function call.

---

## Step-by-step walkthrough

Plan: Day 1 — TF-IDF and its failure. Day 2 — sentence embeddings. Day 3 — the embeddings module (embed everything, save to disk). Day 4 — the similarity search demo.

### Day 1 — TF-IDF first, and watch it fail

Setup:

```sh
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
python -c "import sklearn, sentence_transformers; print('ok')"
```

If that prints `ok`, dependencies are ready. If not: `pip install scikit-learn sentence-transformers`.

Create `scratch_tfidf.py`:

```python
# scratch_tfidf.py — TF-IDF and its synonym blindness
from sklearn.feature_extraction.text import TfidfVectorizer  # turns text into TF-IDF vectors
from sklearn.metrics.pairwise import cosine_similarity       # compares vectors

# Three sentences. 1 and 2 mean the SAME thing with different words.
# 1 and 3 share the word "car" but mean different things.
sentences = [
    "car won't start in the morning",          # 0
    "vehicle fails to crank when cold",        # 1 — same meaning as 0
    "car radio volume too loud",               # 2 — different meaning, shares "car"
]

vec = TfidfVectorizer()                        # default settings are fine for a demo
X = vec.fit_transform(sentences)               # learn vocabulary AND vectorize, one step
# X is a matrix: one row per sentence, one column per distinct word.

sim = cosine_similarity(X)                     # 3x3 matrix of every-pair similarity

print("TF-IDF similarity:")
print(f"  'won't start' vs 'fails to crank':  {sim[0, 1]:.3f}")  # should be near 0!
print(f"  'won't start' vs 'radio too loud':  {sim[0, 2]:.3f}")  # shares 'car'
print("\nVocabulary TF-IDF learned:", sorted(vec.vocabulary_.keys()))
```

```sh
python scratch_tfidf.py
```

**Expected output:** the first similarity is **0.000** — TF-IDF sees *no* connection between "car won't start" and "vehicle fails to crank", because they share zero words. Meanwhile the third sentence may score *higher* against the first just by sharing "car". Stare at this. **This is the exact failure embeddings exist to fix**, and the exact sentence pair from your master plan's done-criterion.

Now confirm it on real data — TF-IDF is still a genuinely useful baseline when words *do* overlap:

```python
# scratch_tfidf_real.py — TF-IDF search over real complaints
import duckdb
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

con = duckdb.connect("data/nhtsa.duckdb")
df = con.execute("""
    SELECT odi_number, summary
    FROM complaints
    WHERE make = 'CHEVROLET' AND summary IS NOT NULL
    LIMIT 2000
""").fetchdf()
con.close()

vec = TfidfVectorizer(max_features=5000,       # keep only the 5000 most common words
                      stop_words="english")    # drop "the", "a", "is"...
X = vec.fit_transform(df["summary"])

query = "the battery caught fire while parked"
q = vec.transform([query])                     # transform (not fit!) the query into the SAME space
scores = cosine_similarity(q, X)[0]            # similarity of query vs all 2000 complaints

top = scores.argsort()[::-1][:5]               # indices of the 5 highest scores
for i in top:
    print(f"{scores[i]:.3f}  {df['summary'].iloc[i][:100]}")
```

**Expected output:** the top hits genuinely mention battery and fire — TF-IDF works when words match. Note also some hits that match on "parked" but have nothing to do with fires. Keep both observations; they are interview material.

**If something goes wrong:**

- `ValueError: empty vocabulary` — your summaries are NULL or empty; the `WHERE summary IS NOT NULL` filter matters. Add `AND LENGTH(summary) > 20` for safety.
- You used `vec.fit_transform([query])` instead of `vec.transform([query])` — that builds a *new* vocabulary from one sentence and breaks everything. Fit once on the corpus; transform queries.

### Day 2 — Sentence embeddings fix the synonym problem

Create `scratch_embed.py`:

```python
# scratch_embed.py — same three sentences, now with embeddings
from sentence_transformers import SentenceTransformer        # the embedding library
from sklearn.metrics.pairwise import cosine_similarity

# First run downloads the model (~90 MB) to ~/.cache — needs internet ONCE.
model = SentenceTransformer("all-MiniLM-L6-v2")

sentences = [
    "car won't start in the morning",
    "vehicle fails to crank when cold",
    "car radio volume too loud",
]

# encode() turns each sentence into a vector of 384 numbers.
emb = model.encode(sentences)
print("Shape:", emb.shape)                     # (3, 384): 3 sentences, 384 numbers each
print("First 5 numbers of sentence 0:", emb[0][:5])

sim = cosine_similarity(emb)
print("\nEmbedding similarity:")
print(f"  'won't start' vs 'fails to crank':  {sim[0, 1]:.3f}")  # now HIGH
print(f"  'won't start' vs 'radio too loud':  {sim[0, 2]:.3f}")  # now LOWER

# The master plan's example pair:
pair = model.encode(["brakes grind when stopping",
                     "grinding noise during braking"])
print(f"\n  brakes-grind pair similarity:       "
      f"{cosine_similarity(pair[:1], pair[1:])[0,0]:.3f}")
```

```sh
python scratch_embed.py
```

**Expected output:** the "won't start / fails to crank" pair now scores high (typically ~0.5–0.7 — well above the radio sentence), and the brakes pair scores very high (~0.8+). Same sentences, opposite verdict from TF-IDF. The model placed them at nearly the same GPS coordinates of meaning.

**If something goes wrong:**

- Download hangs or `HTTPError` — first run needs internet to fetch the model. After that it loads from local cache, fully offline.
- Very slow — first call includes model loading (a few seconds). Encoding 3 sentences after that is instant.
- `Killed` / out of memory — not expected with this small model; close heavy apps and retry.

### Day 3 — The embeddings module: embed all complaints once, save to disk

Embedding tens of thousands of complaints takes minutes. Doing it on every script run would be painful, so we compute once and save the matrix to disk. Create `src/ml/embeddings.py`:

```python
"""Phase 4 — sentence embeddings for NHTSA complaints.

Build once:  python -m src.ml.embeddings build
Search:      python -m src.ml.embeddings search "battery caught fire while parked"
"""
import sys                                       # read command-line arguments
import duckdb
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

DB_PATH = "data/nhtsa.duckdb"
EMB_PATH = "data/complaint_embeddings.npy"       # the saved matrix of vectors
IDS_PATH = "data/complaint_ids.parquet"          # which complaint each row belongs to
MODEL_NAME = "all-MiniLM-L6-v2"


def load_complaints() -> pd.DataFrame:
    """All complaints with usable text, in a stable order."""
    con = duckdb.connect(DB_PATH, read_only=True)
    df = con.execute("""
        SELECT odi_number, make, model, model_year, component, summary
        FROM complaints
        WHERE summary IS NOT NULL AND LENGTH(summary) > 20
        ORDER BY odi_number          -- stable order: row i always = same complaint
    """).fetchdf()
    con.close()
    return df


def build() -> None:
    """Embed every complaint once and save vectors + ids to disk."""
    df = load_complaints()
    print(f"Embedding {len(df)} complaints with {MODEL_NAME} ...")
    model = SentenceTransformer(MODEL_NAME)
    emb = model.encode(
        df["summary"].tolist(),
        batch_size=64,               # encode 64 at a time (memory/speed balance)
        show_progress_bar=True,      # so you can see it's alive
        normalize_embeddings=True,   # unit length -> dot product == cosine similarity
    )
    np.save(EMB_PATH, emb)                       # save the (N, 384) matrix
    df[["odi_number"]].to_parquet(IDS_PATH)      # save the matching row order
    print(f"Saved {emb.shape} -> {EMB_PATH}")


def search(query: str, top_k: int = 10) -> pd.DataFrame:
    """Return the top_k complaints most similar in meaning to `query`."""
    emb = np.load(EMB_PATH)                      # load precomputed vectors (fast)
    ids = pd.read_parquet(IDS_PATH)
    model = SentenceTransformer(MODEL_NAME)
    q = model.encode([query], normalize_embeddings=True)   # embed the query the same way

    scores = cosine_similarity(q, emb)[0]        # query vs every complaint
    top = np.argsort(scores)[::-1][:top_k]       # indices of the highest scores

    # Pull full details for the winners from DuckDB.
    con = duckdb.connect(DB_PATH, read_only=True)
    winners = ids.iloc[top].copy()
    winners["score"] = scores[top]
    details = con.execute("""
        SELECT odi_number, make, model, model_year, component, summary
        FROM complaints WHERE odi_number IN (SELECT odi_number FROM winners)
    """).fetchdf()                               # DuckDB can read the pandas df 'winners'
    con.close()
    out = winners.merge(details, on="odi_number")
    return out.sort_values("score", ascending=False)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "build":
        build()
    elif len(sys.argv) >= 3 and sys.argv[1] == "search":
        results = search(" ".join(sys.argv[2:]))
        for _, r in results.iterrows():
            print(f"\n[{r['score']:.3f}] {r['make']} {r['model']} "
                  f"{r['model_year']} | {r['component']}")
            print(f"  {r['summary'][:200]}")
    else:
        print(__doc__)
```

Build the index:

```sh
python -m src.ml.embeddings build
```

**Expected output:** a progress bar over your complaint count, then `Saved (N, 384) -> data/complaint_embeddings.npy`. For ~20–50k complaints expect a few minutes on a laptop CPU. This runs **once**; searches afterwards are instant.

Two lines worth understanding deeply:

- **`normalize_embeddings=True`** scales every vector to length 1. Then cosine similarity becomes a simple dot product, and comparing "loudness" disappears entirely.
- **`ORDER BY odi_number`** — row `i` of the saved matrix must always correspond to the same complaint. A stable sort order is your guarantee. If you re-ingest data, **rebuild the embeddings**.

**If something goes wrong:**

- `FileNotFoundError: complaint_embeddings.npy` when searching — run `build` first.
- Build is very slow (>30 min) — check `len(df)`; if you accidentally ingested millions of rows, limit to your 5 vehicles in the SQL.
- DuckDB can't see `winners` — DuckDB auto-reads local pandas variables by name; this works in the same function scope. If your version errors, replace with `details = con.execute("SELECT ... WHERE odi_number IN ?", [winners["odi_number"].tolist()]).fetchdf()`.

### Day 4 — The similarity search demo

The demo is already built — now make it shine. Run real searches:

```sh
python -m src.ml.embeddings search "battery caught fire while parked in garage"
python -m src.ml.embeddings search "car shuts off while driving on highway"
python -m src.ml.embeddings search "grinding noise when braking"
```

**Expected output for the first:** 10 complaints, scores roughly 0.6–0.9, nearly all about battery/fire events — including ones that never use the word "fire" ("smoke", "flames", "thermal event", "burned"). That last detail is the demo's punchline: **it found matches that share no words with your query.**

Now run the head-to-head that proves the whole phase. Create `scratch_compare.py`:

```python
# scratch_compare.py — TF-IDF vs embeddings on the same query, side by side
import duckdb
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.ml.embeddings import search            # reuse your module!

QUERY = "vehicle fails to crank"

# --- TF-IDF top 5 ---
con = duckdb.connect("data/nhtsa.duckdb")
df = con.execute("""
    SELECT summary FROM complaints
    WHERE summary IS NOT NULL AND LENGTH(summary) > 20
    ORDER BY odi_number
""").fetchdf()
con.close()
vec = TfidfVectorizer(max_features=5000, stop_words="english")
X = vec.fit_transform(df["summary"])
scores = cosine_similarity(vec.transform([QUERY]), X)[0]
print("=== TF-IDF top 5 ===")
for i in np.argsort(scores)[::-1][:5]:
    print(f"[{scores[i]:.3f}] {df['summary'].iloc[i][:120]}")

# --- Embedding top 5 ---
print("\n=== Embeddings top 5 ===")
for _, r in search(QUERY, top_k=5).iterrows():
    print(f"[{r['score']:.3f}] {r['summary'][:120]}")
```

```sh
python -m scratch_compare 2>/dev/null || python scratch_compare.py
```

**Expected output:** TF-IDF's top 5 fixate on the literal word "crank" (or return weak matches); the embedding top 5 include "won't start", "no start condition", "engine does not turn over" — synonym phrasings TF-IDF cannot see. Screenshot this. It goes in your README and your interview folder. Then clean up:

```sh
rm scratch_tfidf.py scratch_tfidf_real.py scratch_embed.py scratch_compare.py
```

---

## Self-test checkpoint

**Q1. What is an embedding, using the GPS analogy?**
A: A list of ~384 numbers that act like GPS coordinates for meaning — the model places each sentence at a point in "meaning space", and sentences about the same thing land close together, even with completely different words.

**Q2. Why does TF-IDF think "car won't start" and "vehicle fails to crank" are unrelated?**
A: TF-IDF only compares word spellings, weighted by rarity. These sentences share zero distinctive words, so their TF-IDF similarity is essentially 0. It has no concept that "start" and "crank" mean the same thing here.

**Q3. Then why teach TF-IDF at all?**
A: Baseline before fancy. It's fast, transparent, needs no neural network, and works well when vocabulary overlaps. Knowing exactly *where* it fails is what justifies the heavier model — and that justification is the interview answer.

**Q4. What is cosine similarity, and why direction instead of distance?**
A: A score (−1 to 1) for how much two vectors point the same way. Direction captures *topic*; vector length partly reflects text length and emphasis. Two complaints about the same defect, one long one short, point the same way — cosine sees them as similar.

**Q5. What does `normalize_embeddings=True` do?**
A: Scales every vector to length 1, so dot product equals cosine similarity — simpler and faster, and length differences can never affect rankings.

**Q6. Why save embeddings to a `.npy` file instead of recomputing?**
A: Encoding tens of thousands of texts takes minutes; loading a saved matrix takes milliseconds. Compute once, reuse everywhere — Phase 5 clustering reads this exact file.

**Q7. You re-ran ingestion and added 3,000 new complaints. What must you do?**
A: Rebuild the embeddings (`python -m src.ml.embeddings build`). The saved matrix and the ID file must always describe the same rows in the same order.

**Q8. Why `vec.transform(query)` and never `vec.fit_transform(query)` at search time?**
A: `fit` learns the vocabulary. Fitting on the query alone creates a new, tiny vocabulary that doesn't match the corpus matrix — comparisons become meaningless. Fit once on the corpus; only transform queries.

---

## Common beginner mistakes

1. **Re-fitting the TF-IDF vectorizer on the query.** Vocabulary must come from the corpus only. Query gets `transform`, never `fit_transform`.
2. **Embedding order drift.** Saving embeddings without a stable sort, then loading complaints in a different order — every similarity result is silently attached to the wrong complaint. Always `ORDER BY odi_number` and rebuild after re-ingestion.
3. **Comparing TF-IDF vectors with embedding vectors.** They live in completely different spaces (5,000-dim word space vs 384-dim meaning space). Cosine between them is meaningless. Compare like with like.
4. **Re-encoding the whole corpus on every search.** That's minutes per query. Encode the corpus once to disk; encode only the query at search time (milliseconds).
5. **Feeding empty/NULL summaries to the model.** They produce junk vectors that pollute every search. Filter `summary IS NOT NULL AND LENGTH(summary) > 20` at load time.
6. **Treating similarity scores as percentages.** 0.62 is not "62% the same". Scores are only meaningful *relative to each other* in the same model's space — use them for ranking, not as absolute truth.

---

## Definition of done

Matching the master plan's Phase 4 done-criteria:

- [ ] `src/ml/embeddings.py` exists with `build` and `search` commands, both run cleanly.
- [ ] `data/complaint_embeddings.npy` + `data/complaint_ids.parquet` exist and match your complaint count.
- [ ] The similarity demo works: paste any complaint text, get the 10 most similar with scores.
- [ ] You ran the TF-IDF vs embeddings head-to-head and saved the screenshot/output.
- [ ] You can explain — without notes — why TF-IDF thinks "car won't start" and "vehicle fails to crank" are unrelated, but embeddings know they're the same.
- [ ] You can recite the GPS-coordinates-for-meaning analogy naturally.
- [ ] Scratch files deleted; module committed to git.

---

## Interview checkpoint

**Q: "What is an embedding?"**

Model answer — and remember, you answer with your own demo, not a definition: *"An embedding turns a sentence into a list of numbers — in my project, 384 of them — that work like GPS coordinates for meaning. Sentences that mean the same thing land at nearly the same coordinates even if they share no words. I can show you: in my NHTSA complaint system, I search 'vehicle fails to crank' and get back complaints saying 'car won't start' and 'engine does not turn over'. I built a TF-IDF baseline first, and it scores those exact pairs at zero similarity because it only matches word spellings. That failure is precisely what justified moving to sentence transformers — I used all-MiniLM-L6-v2, small enough to run on a laptop CPU, and compared candidates with cosine similarity, which measures direction in meaning-space rather than distance, so a long complaint and a short one about the same defect still match."*

**Likely follow-up — "Why MiniLM and not something bigger?"**: *"It's free, runs locally with no API cost, and at my data scale retrieval quality was clearly sufficient — the demo finds synonym matches reliably. If precision became the bottleneck I'd benchmark a larger model against a labeled sample before paying the cost."*

---

## What's next

**Phase 5 → `phase5_clustering.md`**: you can now measure how similar any two complaints are — so let all 50,000 of them organize themselves into piles of "same underlying defect", automatically.
