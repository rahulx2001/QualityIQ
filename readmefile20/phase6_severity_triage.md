# Phase 6 — Severity Triage: Your First Supervised Model

**Part of Master Plan v2 — Phase 6 (Weeks 12–13)**

---

## What you will achieve

- Train your first **supervised** ML model — a model that learns from labeled examples.
- Use the labels NHTSA already gives you for free: crash flag, fire flag, injury count.
- Build a model that reads a new complaint and predicts: **"Is this dangerous?"**
- Learn the #1 beginner-killer concept: **data leakage** — and how to avoid it.
- Build a logistic regression baseline first, then XGBoost, and compare them honestly.
- Learn why "95% accuracy" can be a lie, and which metrics actually matter here.
- Ship `src/ml/severity.py` plus an honest evaluation report with a confusion matrix, precision/recall, and error analysis.

---

## Why this matters

Imagine a safety team at a car company. Thousands of complaints arrive every week. A human can read maybe 100 per day. Somewhere in that pile is a complaint that says *"my engine caught fire on the highway with my kids in the car."*

If that complaint sits unread for three weeks, that is a business disaster and a human tragedy. Your model is the triage nurse: it reads everything instantly and pushes the dangerous ones to the top of the queue.

For interviews, this phase gives you the most-asked ML interview topics in one real project:

- Train/test split and data leakage (asked in almost every ML interview).
- Precision vs recall, explained with a story you actually lived.
- Class imbalance ("Your model is 95% accurate — why might that be meaningless?").
- Baseline-first thinking (logistic regression before XGBoost) — a senior-engineer signal.

---

## Concepts explained simply

### Supervised learning

Until now you used **unsupervised** methods (anomaly detection, clustering) — no answer key. Supervised learning is different: you show the model thousands of examples **with the correct answer attached**, like flashcards. Complaint text on the front, "dangerous / not dangerous" on the back. The model studies the flashcards and learns the pattern.

Your answer key is built into the data: NHTSA records whether each complaint involved a **crash**, a **fire**, or **injuries**. We define:

> **dangerous = crash OR fire OR (injuries > 0)**

### Train/test split

You never grade a student on the exact questions they studied. You hold back some questions for the exam. Same here:

- **Training set** — the flashcards. The model learns from these.
- **Test set** — the exam. The model has *never* seen these. Performance here is the only number you can trust.

### Data leakage (the #1 beginner-killer)

**Leakage = the exam answers sneaking into the flashcards.** The model looks brilliant in testing and then fails in the real world. It is the most common way beginners fool themselves. Concrete examples in OUR data:

1. **The label hiding inside the features.** Our label is built from the crash/fire/injury columns. If you also feed those columns to the model as input features, the model just reads the answer off the page. 100% accuracy, zero usefulness. The model must predict danger **from the text and basic metadata only** — things known the moment the complaint arrives.
2. **Duplicate complaints across the split.** NHTSA data has near-duplicates (the same person filing twice, dealer and owner filing the same event). If one copy lands in training and its twin lands in the test set, the model "remembers" the answer. Your test score is inflated. Fix: deduplicate **before** splitting.
3. **Future information leaking into the past.** If you split randomly, your training set contains complaints from 2023 while your test set contains complaints from 2019. The model learns vocabulary about defects that had not been discovered yet, then gets "tested" on the past. In production the model only ever sees the past and predicts the future. Fix: **split by time** — train on older complaints, test on newer ones.
4. **Fitting the TF-IDF vectorizer on all data.** TF-IDF learns word statistics. If it learns them from the test set too, test information leaks in quietly. Fix: `fit` on training data only, `transform` the test data.

Burn this rule in: **anything you learn from data, you learn from the training set only.**

### TF-IDF features (quick recap from Phase 4)

A model needs numbers, not words. TF-IDF turns each complaint into a long vector of word scores: common-everywhere words (like "vehicle") score low, distinctive words (like "smoke", "flames") score high. It is simple, fast, and a strong baseline for text classification.

### Logistic regression

The simplest serious classifier. Think of it as a **weighted checklist**: every word gets a weight ("fire" = +3.1, "rattle" = −0.4). Add up the weights for the words in a complaint, pass the sum through a squashing function, and you get a probability between 0 and 1. Two big virtues: it is fast, and you can **read the weights** to see exactly why it decided what it decided.

### XGBoost

A team of small decision trees built one after another, where each new tree focuses on fixing the mistakes of the previous ones. It can capture interactions logistic regression cannot ("fire" + "while driving" together is worse than either alone). It often wins on tabular data — but it is harder to interpret. We try it **after** the baseline, and we keep it only if it actually wins.

### Class imbalance, and why accuracy lies

In our data, maybe 1 complaint in 12 is dangerous. Now meet the laziest model in the world: it predicts "not dangerous" for **everything**. Its accuracy? About 92%. It sounds great and it is completely useless — it never catches a single fire.

That is why **"95% accuracy can be meaningless."** When one class is rare, accuracy mostly measures how rare it is.

### Confusion matrix, precision, recall, F1

The confusion matrix is a 2×2 scorecard of the four possible outcomes:

|  | Predicted: dangerous | Predicted: safe |
|---|---|---|
| **Actually dangerous** | True Positive (TP) — caught it | **False Negative (FN) — a fire report nobody read** |
| **Actually safe** | False Positive (FP) — false alarm | True Negative (TN) — correctly ignored |

- **Precision** = TP / (TP + FP). *"When the model raises its hand, how often is it right?"* Low precision = analysts waste time on false alarms.
- **Recall** = TP / (TP + FN). *"Of all the truly dangerous complaints, how many did we catch?"* Low recall = fires slip through unread.
- **F1** = the harmonic mean of precision and recall — one number balancing both.

**Our business decision:** a false negative is a fire report nobody read. A false positive is ten wasted minutes for an analyst. The costs are not equal. So we **optimize recall on the dangerous class**, and we accept somewhat lower precision to get it. You make this trade-off explicit by lowering the decision threshold (e.g., flag anything above 30% probability instead of 50%).

---

## Step-by-step walkthrough

All commands assume macOS with the `sh` shell, run from the project root.

### Day 1 — Build the label and split the data safely

First, activate your environment and inspect the data:

```sh
cd /Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
python -c "import duckdb; con = duckdb.connect('data/nhtsa.duckdb'); print(con.sql('DESCRIBE complaints'))"
```

Check the exact column names for the crash flag, fire flag, and injury count. The code below assumes `crash`, `fire`, and `injuries`. **If your columns are named differently (e.g., `crash_flag`), change the SQL to match.**

Create the file `src/ml/severity.py` and start with the data-loading part:

```python
"""Phase 6: severity triage — predict whether a complaint is dangerous.

Label: dangerous = crash OR fire OR injuries > 0.
Features: complaint TEXT + safe metadata only (no label columns!).
Split: BY TIME, after deduplication, to prevent leakage.
"""

import duckdb                      # to read our complaint warehouse
import pandas as pd                # for dataframes
import numpy as np                 # for numeric helpers

DB_PATH = "data/nhtsa.duckdb"      # the DuckDB file built in Phase 1


def load_data() -> pd.DataFrame:
    """Load complaints with a binary 'dangerous' label attached."""
    con = duckdb.connect(DB_PATH, read_only=True)   # open the database read-only
    df = con.sql("""
        SELECT
            odi_number,                              -- unique complaint ID
            make, model, model_year,                 -- vehicle metadata (safe to use)
            component,                               -- affected component (safe to use)
            summary,                                 -- the complaint text (main feature)
            date_received,                           -- needed for the time-based split
            -- THE LABEL: dangerous if crash OR fire OR any injuries.
            -- These columns are used HERE and ONLY here. They must never
            -- appear as model input features — that would be leakage.
            (crash OR fire OR injuries > 0)::INT AS dangerous
        FROM complaints
        WHERE summary IS NOT NULL                    -- text is our main signal
          AND length(summary) > 20                   -- drop empty/junk entries
    """).df()                                        # fetch as a pandas DataFrame
    con.close()                                      # always close the connection
    return df


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Remove near-duplicate complaints BEFORE splitting.

    Why: if a duplicate lands in train and its twin in test, the model
    'remembers' the answer and the test score is inflated (leakage).
    """
    before = len(df)                                          # count rows before
    df = df.drop_duplicates(subset=["odi_number"])            # exact ID duplicates
    # Near-duplicates: same vehicle + same first 200 chars of text.
    df = df.assign(text_key=df["summary"].str[:200].str.lower())
    df = df.drop_duplicates(subset=["make", "model", "model_year", "text_key"])
    df = df.drop(columns=["text_key"])                        # remove helper column
    print(f"Deduplication: {before} -> {len(df)} rows")       # show what we removed
    return df


def time_split(df: pd.DataFrame, test_fraction: float = 0.2):
    """Split by TIME: oldest 80% = train, newest 20% = test.

    Why not random? In production the model is trained on the past and
    predicts the future. A random split lets future vocabulary leak into
    training, which inflates scores.
    """
    df = df.sort_values("date_received")              # oldest first
    cut = int(len(df) * (1 - test_fraction))          # index where test begins
    train = df.iloc[:cut]                             # everything before the cut
    test = df.iloc[cut:]                              # everything after the cut
    print(f"Train: {len(train)} rows up to {train['date_received'].max()}")
    print(f"Test:  {len(test)} rows from {test['date_received'].min()}")
    print(f"Dangerous rate — train: {train['dangerous'].mean():.1%}, "
          f"test: {test['dangerous'].mean():.1%}")    # see the class imbalance
    return train, test
```

Run a quick check:

```sh
python -c "
from src.ml.severity import load_data, deduplicate, time_split
df = deduplicate(load_data())
train, test = time_split(df)
"
```

**Expected output** (your numbers will differ):

```
Deduplication: 41230 -> 39876 rows
Train: 31900 rows up to 2022-08-14
Test:  7976 rows from 2022-08-14
Dangerous rate — train: 8.3%, test: 9.1%
```

Look at that dangerous rate. Less than 10%. That number is your class imbalance, and it shapes everything that follows.

**Troubleshooting:**
- `Binder Error: column "crash" not found` → run the `DESCRIBE complaints` command above and fix the column names in the SQL.
- `ModuleNotFoundError: No module named 'src'` → run from the project root, and make sure `src/__init__.py` and `src/ml/__init__.py` exist (`touch src/__init__.py src/ml/__init__.py`).

### Day 2 — Logistic regression baseline with TF-IDF

Add to `src/ml/severity.py`:

```python
from sklearn.feature_extraction.text import TfidfVectorizer   # text -> numbers
from sklearn.linear_model import LogisticRegression           # the baseline model
from sklearn.metrics import (classification_report,           # precision/recall table
                             confusion_matrix)                # the 2x2 scorecard


def train_baseline(train: pd.DataFrame, test: pd.DataFrame):
    """Logistic regression on TF-IDF features. Our honest baseline."""
    # Fit the vectorizer on TRAINING TEXT ONLY (anything learned from
    # data must be learned from the training set — the anti-leakage rule).
    vectorizer = TfidfVectorizer(
        max_features=20000,        # keep the 20k most frequent terms
        ngram_range=(1, 2),        # single words AND two-word phrases
        min_df=3,                  # ignore terms seen in fewer than 3 complaints
        stop_words="english",      # drop "the", "and", etc.
    )
    X_train = vectorizer.fit_transform(train["summary"])   # learn vocab + transform
    X_test = vectorizer.transform(test["summary"])         # transform ONLY (no fit!)
    y_train = train["dangerous"].values                    # labels for training
    y_test = test["dangerous"].values                      # labels for the exam

    model = LogisticRegression(
        max_iter=1000,             # give the optimizer room to converge
        class_weight="balanced",   # pay MORE attention to the rare dangerous class
    )
    model.fit(X_train, y_train)    # learn the word weights

    y_prob = model.predict_proba(X_test)[:, 1]   # probability of "dangerous"
    y_pred = (y_prob >= 0.5).astype(int)         # default 0.5 threshold (for now)

    print("=== Logistic regression baseline ===")
    print(confusion_matrix(y_test, y_pred))                       # the 2x2 scorecard
    print(classification_report(y_test, y_pred,
                                target_names=["safe", "dangerous"]))

    # Interpretability bonus: which words push toward "dangerous"?
    words = np.array(vectorizer.get_feature_names_out())   # all vocabulary terms
    top = np.argsort(model.coef_[0])[-15:]                 # 15 biggest weights
    print("Top danger words:", words[top][::-1])           # strongest first

    return model, vectorizer, y_test, y_prob
```

**Expected output** (shape, not exact numbers):

```
=== Logistic regression baseline ===
[[6310  940]
 [ 210  516]]
              precision    recall  f1-score   support
        safe       0.97      0.87      0.92      7250
   dangerous       0.35      0.71      0.47       726
Top danger words: ['fire' 'flames' 'crash' 'smoke' 'hit' 'caught fire' ...]
```

Read it like a story: of 726 truly dangerous complaints, the model caught 516 (recall 0.71) and missed 210. Those 210 are fire reports nobody read. Of everything it flagged, only 35% were truly dangerous (precision 0.35) — analysts see false alarms, but that is the trade we chose.

**Troubleshooting:**
- Recall near 0? You probably forgot `class_weight="balanced"`. Without it, the model learns the lazy "say safe always" strategy.
- Suspiciously perfect scores (precision and recall both ≈ 1.0)? You leaked the label. Check that `crash`, `fire`, `injuries` are not in your features, and that you deduplicated before splitting.

### Day 3 — XGBoost challenger

Add to `src/ml/severity.py`:

```python
from xgboost import XGBClassifier        # gradient-boosted trees


def train_xgboost(X_train, y_train, X_test, y_test):
    """XGBoost challenger. Keep it only if it beats the baseline."""
    # scale_pos_weight tells XGBoost how rare the positive class is,
    # so it does not learn the lazy "always safe" strategy.
    imbalance = (y_train == 0).sum() / (y_train == 1).sum()   # e.g. ~11.0

    model = XGBClassifier(
        n_estimators=300,            # number of trees in the team
        max_depth=6,                 # how deep each tree may go
        learning_rate=0.1,           # how big a correction each tree makes
        scale_pos_weight=imbalance,  # the class-imbalance fix
        eval_metric="logloss",       # standard probability-quality metric
        n_jobs=-1,                   # use all CPU cores
    )
    model.fit(X_train, y_train)      # XGBoost accepts sparse TF-IDF directly

    y_prob = model.predict_proba(X_test)[:, 1]   # danger probabilities
    y_pred = (y_prob >= 0.5).astype(int)         # default threshold

    print("=== XGBoost ===")
    print(confusion_matrix(y_test, y_pred))
    print(classification_report(y_test, y_pred,
                                target_names=["safe", "dangerous"]))
    return model, y_prob
```

Compare against the baseline. Be honest: sometimes XGBoost wins by a little, sometimes it does not. Either result is a great interview story. *"I tried XGBoost; it improved dangerous-class F1 by 0.03 over logistic regression, so I kept it"* — or — *"it didn't beat the baseline, so I shipped the simpler model."* Both answers sound senior.

### Day 4 — Tune the threshold for recall

The 0.5 threshold is just a default. We decided a missed fire costs far more than a false alarm, so we lower the bar. Add:

```python
from sklearn.metrics import precision_recall_curve   # all thresholds at once


def choose_threshold(y_test, y_prob, min_recall: float = 0.85):
    """Pick the threshold that achieves our recall target on dangerous.

    Business rule: we refuse to miss more than 15% of dangerous
    complaints. Among thresholds that satisfy that, pick the one with
    the best precision (fewest false alarms).
    """
    precision, recall, thresholds = precision_recall_curve(y_test, y_prob)
    ok = recall[:-1] >= min_recall            # thresholds meeting the recall target
    if not ok.any():                          # target impossible? say so honestly
        print(f"No threshold reaches recall {min_recall}")
        return 0.5
    best_idx = np.argmax(precision[:-1] * ok)             # best precision among ok
    t = thresholds[best_idx]                              # the chosen threshold
    print(f"Threshold {t:.2f} -> recall {recall[best_idx]:.2f}, "
          f"precision {precision[best_idx]:.2f}")
    return t
```

**Expected output:**

```
Threshold 0.31 -> recall 0.85, precision 0.28
```

Read that out loud: *"to catch 85% of dangerous complaints, we accept that only ~28% of flags are real."* That sentence — costs, trade-off, decision — is exactly what interviewers want to hear.

> One honest note: choosing the threshold using the test set is mild "peeking." The cleaner way is a third **validation** split (or pick the threshold on the training data). Mention this trade-off in your report — knowing it exists is the point.

### Day 5 — Error analysis and the honest evaluation report

Numbers without reading the mistakes is half a job. Add:

```python
def error_analysis(test: pd.DataFrame, y_test, y_prob, threshold: float,
                   n: int = 10):
    """Print the worst mistakes so a human can learn from them."""
    y_pred = (y_prob >= threshold).astype(int)        # final decisions
    test = test.copy()                                # avoid pandas warnings
    test["prob"] = y_prob                             # attach probabilities
    test["pred"] = y_pred                             # attach decisions

    # FALSE NEGATIVES: truly dangerous, model said safe. THE costly error.
    fn = test[(test["dangerous"] == 1) & (test["pred"] == 0)]
    fn = fn.sort_values("prob")                       # most confident misses first
    print(f"\n=== {len(fn)} FALSE NEGATIVES (missed dangers) — worst {n} ===")
    for _, row in fn.head(n).iterrows():
        print(f"[p={row['prob']:.2f}] {row['component']}: "
              f"{row['summary'][:150]}")

    # FALSE POSITIVES: safe, but model shouted danger.
    fp = test[(test["dangerous"] == 0) & (test["pred"] == 1)]
    fp = fp.sort_values("prob", ascending=False)      # most confident alarms first
    print(f"\n=== {len(fp)} FALSE POSITIVES (false alarms) — worst {n} ===")
    for _, row in fp.head(n).iterrows():
        print(f"[p={row['prob']:.2f}] {row['component']}: "
              f"{row['summary'][:150]}")
```

Tie it all together with a `main` block at the bottom of `src/ml/severity.py`:

```python
if __name__ == "__main__":
    df = deduplicate(load_data())                     # load + clean
    train, test = time_split(df)                      # leak-free split
    model, vec, y_test, y_prob = train_baseline(train, test)   # baseline
    X_train = vec.transform(train["summary"])          # reuse fitted vectorizer
    X_test = vec.transform(test["summary"])
    xgb, y_prob_xgb = train_xgboost(X_train, train["dangerous"].values,
                                    X_test, y_test)   # challenger
    t = choose_threshold(y_test, y_prob_xgb)          # business threshold
    error_analysis(test, y_test, y_prob_xgb, t)       # read the mistakes
```

Run it:

```sh
python -m src.ml.severity
```

Then write `reports/severity_evaluation.md` by hand (10–20 lines): the confusion matrix, precision/recall at your chosen threshold, the baseline-vs-XGBoost comparison, and 3 patterns you found in the errors. Common patterns you will likely find: complaints describing a *near*-crash ("almost hit a wall") flagged as dangerous; dangerous complaints written calmly with no scary words; "fire" used metaphorically.

---

## Self-test checkpoint

1. Why must the crash/fire/injury columns never be input features?
2. Your model scores 99.5% on the test set. Happy or suspicious — and what three things do you check?
3. Why do we split by time instead of randomly?
4. In this project, which is worse: a false positive or a false negative? Why?
5. Define precision and recall using the fire-report story, no formulas.
6. Why does a model with 92% accuracy possibly catch zero fires?
7. Why do we fit TF-IDF on the training set only?
8. What does lowering the decision threshold from 0.5 to 0.3 do to recall and precision?

*Answers at the end of this file.*

## Common beginner mistakes

1. **Feeding the label to the model.** Including `crash`, `fire`, or `injuries` as features. The model reads the answer off the page. Perfect score, useless model.
2. **Random split with duplicates present.** Twins land on both sides of the split and the model "remembers" answers. Always deduplicate first, then split by time.
3. **Fitting the vectorizer on all data.** `vectorizer.fit_transform(all_text)` before splitting leaks test-set word statistics. Fit on train, transform test.
4. **Trusting accuracy on imbalanced data.** With 8% dangerous, "always safe" gets 92% accuracy and catches nothing. Look at per-class recall first.
5. **Forgetting class weights.** Without `class_weight="balanced"` / `scale_pos_weight`, the model learns the lazy strategy and dangerous-class recall collapses.
6. **Skipping error analysis.** The metrics tell you *how much* the model fails; only reading the failed complaints tells you *why* — and gives you interview stories.

## Definition of done

- [ ] `src/ml/severity.py` runs end-to-end with `python -m src.ml.severity`.
- [ ] Data is deduplicated before a **time-based** split.
- [ ] No label-derived column appears in the features.
- [ ] Logistic regression baseline trained and reported **before** XGBoost.
- [ ] Threshold chosen with an explicit business reason (recall ≥ 0.85 on dangerous).
- [ ] `reports/severity_evaluation.md` exists: confusion matrix, precision/recall, baseline-vs-XGBoost, 3 error patterns.
- [ ] **You can explain precision vs recall using the fire-report example without notes.**

## Interview checkpoint

**Q: "Your model is 95% accurate — why might that be meaningless?"**
A: *"Because of class imbalance. In my NHTSA data only ~8% of complaints were dangerous, so a model that says 'safe' for everything scores ~92% accuracy while catching zero fires. Accuracy mostly measures how rare the positive class is. I evaluated with a confusion matrix and per-class precision and recall, and I optimized recall on the dangerous class because a false negative there is a fire report nobody read."*

**Q: "What is data leakage and how did you prevent it?"**
A: *"Leakage is when information unavailable at prediction time sneaks into training. I had three concrete risks: the label columns themselves (crash/fire/injury flags) which I excluded from features; near-duplicate complaints, which I removed before splitting so twins couldn't land on both sides; and time travel, which I prevented with a chronological split — train on older complaints, test on newer ones. I also fit TF-IDF on training text only."*

**Q: "Why logistic regression before XGBoost?"**
A: *"Baseline first. Logistic regression is fast, interpretable — I could read which words drive 'dangerous' — and it sets the bar. XGBoost has to beat that bar to earn its complexity. In my run it improved dangerous-class F1 modestly, so I could defend either choice with numbers."*

## What's next

Phase 7 — the moat: a time-travel backtest proving the system alerted on real defects **before** the official recalls. Open `phase7_backtest.md`.

---

## Self-test answers

1. Because the label is computed *from* those columns. Feeding them in lets the model copy the answer — perfect test scores, zero real-world value, since those flags describe the outcome you are trying to predict.
2. Suspicious. Check: (a) label columns in the features, (b) duplicates across the train/test split, (c) vectorizer or any preprocessing fitted on the full dataset.
3. Because production models train on the past and predict the future. A random split puts future complaints (and future-defect vocabulary) into training, inflating scores in a way that won't survive contact with reality.
4. A false negative — a truly dangerous complaint marked safe means a fire report nobody read. A false positive only costs an analyst a few minutes of review.
5. Precision: when the system shouts "fire risk!", how often is it actually a fire risk? Recall: of all the real fire risks that came in, how many did the system shout about?
6. If 92% of complaints are safe, predicting "safe" for every single complaint is right 92% of the time — while flagging nothing. High accuracy, zero recall on the class that matters.
7. TF-IDF learns vocabulary and word statistics from data. If it learns from test data, test information has leaked into the features — a subtle form of cheating.
8. Recall goes up (you flag more, so you miss fewer real dangers); precision goes down (more flags means more false alarms). The threshold is the dial that trades one for the other.
