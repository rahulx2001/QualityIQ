# Severity Classification Notebook — Complete Execution Guide

> This guide maps exactly to your `severity_classification.ipynb` notebook. Every cell is explained: **what to do**, **what the code means**, **why XGBoost**, **what to infer from results**, and **how it connects to the dashboard**.

---

## 🧭 Big Picture: Why Severity Classification?

Right now, a human reads every complaint and manually assigns "Low", "Medium", or "Critical." That takes time and is inconsistent — different agents might rate the same complaint differently.

**Severity classification trains a model to do this automatically.** A new ticket comes in → model instantly predicts severity → high-severity tickets get routed to senior engineers immediately.

This is **supervised learning** — unlike clustering (unsupervised), here we have labels (the severity column) that the model learns from.

### Why XGBoost Specifically?

| Model | How It Works | Typical Accuracy | Speed | Why / Why Not |
|---|---|---|---|---|
| Logistic Regression | Draws straight lines between classes | ~55-65% | ⚡⚡⚡ | ❌ Too simple — can't capture non-linear patterns like "safety words + high caps_ratio = Critical" |
| Random Forest | Many decision trees vote together | ~68-75% | ⚡⚡ | ❌ Good but not the best for tabular data |
| **XGBoost** | Decision trees that learn from each other's mistakes | **~75-85%** | ⚡⚡ | ✅ Industry standard for tabular data. Built-in feature importance. |
| Neural Network | Complex brain-like layers | ~70-80% | 🐢 | ❌ Needs more data than 10K. Overkill for structured features. |

**How XGBoost works (plain English):**
1. Build Tree 1 → it makes some predictions, gets some wrong
2. Build Tree 2 → it focuses on the mistakes Tree 1 made, tries to fix them
3. Build Tree 3 → focuses on remaining mistakes from Trees 1+2
4. ... repeat 200 times
5. Final prediction = all 200 trees vote together

Like a student who takes a test, reviews wrong answers, takes it again, and keeps improving. Each tree is slightly better than the last.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `data/processed/features.csv` | `feature_engineering.py` | 10K tickets with 22 engineered features + `severity_encoded` target |

The feature engineering script already created: text features (text_length, word_count, exclamation_count, caps_ratio, negative_word_count, urgency_word_count, has_safety_mention), metadata features (encoded product, component, region, source), time features (month, day_of_week, is_weekend), and derived features (product_complaint_rate, component_complaint_rate, weekly_count).

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
Explain the goal: train a model that predicts ticket severity (Low/Medium/Critical) from text features + metadata features.

Mention:
- **Model**: XGBoost (gradient-boosted decision trees)
- **Input**: 22 engineered features from `features.csv`
- **Target**: `severity_encoded` (0=Low, 1=Medium, 2=Critical)
- **Output**: Trained model (`.pkl`), accuracy metrics, feature importance chart

---

### 💻 Cell 2 — Imports & Load Data

**What to do:**
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score,
    ConfusionMatrixDisplay
)
import joblib
import os
import warnings
warnings.filterwarnings("ignore")

sns.set_theme(style="whitegrid")

df = pd.read_csv("data/processed/features.csv")
print(f"✅ Loaded {len(df)} tickets with {len(df.columns)} columns")
```

**Why `warnings.filterwarnings("ignore")`?**
XGBoost prints harmless deprecation warnings during training. They clutter the output without being useful. We suppress them for clean notebooks.

---

### 📘 Cell 3 — Feature Selection Explanation Markdown

**What to write:**
Explain that not all 42 columns in `features.csv` should be used as features:

- **Features (X)** = columns the model learns FROM (text_length, word_count, product_encoded, etc.)
- **Target (y)** = the column the model tries to PREDICT (severity_encoded)
- **Excluded columns** = identifiers (ticket_id, customer_id), raw text (description, cleaned_text), date strings, and the target itself

The golden rule: **features should contain information available BEFORE you know the severity.** If you accidentally include `severity` as a feature, the model just memorizes the answer — it's cheating, and accuracy would be 100% (useless).

---

### 💻 Cell 4 — Prepare Features (X) and Target (y)

**What to do:**
```python
# Feature columns — things the model "sees"
feature_columns = [
    # Text features
    "text_length", "word_count", "exclamation_count", "question_count",
    "caps_ratio", "negative_word_count", "urgency_word_count", "has_safety_mention",
    
    # Metadata features
    "product_category_encoded", "product_name_encoded", "component_encoded",
    "region_encoded", "source_encoded",
    
    # Time features
    "month", "day_of_week", "is_weekend",
    
    # Derived features
    "product_complaint_rate", "component_complaint_rate",
    "weekly_count", "is_repeat_encoded",
]

# Check which features exist
available = [c for c in feature_columns if c in df.columns]
missing = [c for c in feature_columns if c not in df.columns]
if missing:
    print(f"⚠️  Missing: {missing}")

print(f"✅ Using {len(available)} features")

# Create X and y
X = df[available].fillna(df[available].median())
y = df["severity_encoded"]

print(f"📐 X shape: {X.shape}")
print(f"🎯 Target distribution:")
for val, label in [(0, "Low"), (1, "Medium"), (2, "Critical")]:
    count = (y == val).sum()
    print(f"   {label} ({val}): {count} ({count/len(y)*100:.1f}%)")
```

**Why `.fillna(df[available].median())`?**
Some features might have NaN values (e.g., if a weekly_count calculation had a missing week). XGBoost can handle NaN, but it's cleaner to fill them with the column median — the "typical" value. Median is better than mean because it's not affected by outliers.

**What to infer from target distribution:**
- ~33% each (Low, Medium, Critical) = **balanced** → standard training works fine
- 5% Critical, 60% Low = **imbalanced** → need `scale_pos_weight` or class weights during training
- This check directly determines whether you add class balancing (next cell)

---

### 📘 Cell 5 — Train-Test Split Explanation Markdown

**What to write:**
Explain train-test split:

**Why split?** If you train AND test on the same data, the model memorizes answers instead of learning patterns. It's like studying from the answer key — you'll ace that specific test but fail any new questions.

**80/20 split** = 8,000 tickets for training (learning patterns), 2,000 tickets for testing (checking if it actually learned)

**stratify=y** = keeps the Low/Medium/Critical ratio the same in both sets. Without this, random chance might put 50% Critical in training and only 10% in testing — unfair evaluation.

---

### 💻 Cell 6 — Train-Test Split

**What to do:**
```python
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y,
)

print(f"Training: {X_train.shape[0]} tickets ({X_train.shape[0]/len(X)*100:.0f}%)")
print(f"Testing:  {X_test.shape[0]} tickets ({X_test.shape[0]/len(X)*100:.0f}%)")

# Verify class balance is preserved
print(f"\nClass balance check:")
for val, label in [(0, "Low"), (1, "Medium"), (2, "Critical")]:
    train_pct = (y_train == val).sum() / len(y_train) * 100
    test_pct = (y_test == val).sum() / len(y_test) * 100
    print(f"   {label}: Train={train_pct:.1f}%, Test={test_pct:.1f}%")
```

**What to verify:**
Train and test percentages should be nearly identical for each class. If they differ by more than 2%, something went wrong with stratification.

---

### 📘 Cell 7 — XGBoost Training Explanation Markdown

**What to write:**
Explain the XGBoost parameters:

- `n_estimators=200` = build 200 trees, each correcting previous mistakes
- `max_depth=6` = each tree can ask up to 6 yes/no questions
- `learning_rate=0.1` = each tree makes small corrections (not huge jumps)
- `subsample=0.8` = each tree sees 80% of training data (adds randomization)
- `colsample_bytree=0.8` = each tree sees 80% of features (adds randomization)

Why randomization? Without it, all 200 trees would be identical. By showing each tree a different random subset of data and features, they make **different mistakes** — and when they vote together, the diversity leads to better overall predictions. This is called "ensemble diversity."

---

### 💻 Cell 8 — Train XGBoost

**What to do:**
```python
model = xgb.XGBClassifier(
    n_estimators=200,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=5,
    random_state=42,
    eval_metric="mlogloss",
    verbosity=0,
)

model.fit(
    X_train, y_train,
    eval_set=[(X_test, y_test)],
    verbose=False,
)

print("✅ Training complete!")
```

**What `eval_set=[(X_test, y_test)]` does:**
Monitors performance on the test set DURING training. XGBoost internally tracks if the model is improving or starting to overfit. This doesn't change the training — it's just monitoring.

**What `min_child_weight=5` means:**
"Don't create a rule based on fewer than 5 examples." Prevents the model from memorizing individual tickets instead of learning general patterns.

**What `eval_metric="mlogloss"` means:**
"Multi-class logarithmic loss" — the standard metric for 3+ class classification. Lower = better. You don't need to understand the math — just know that XGBoost uses this internally to decide when to stop building trees.

---

### 📘 Cell 9 — Evaluation Explanation Markdown

**What to write:**
Explain the evaluation metrics:

- **Accuracy** = "Of all predictions, how many were correct?" (e.g., 82% accuracy = 82 out of 100 predictions were right)
- **Precision** = "Of all tickets I predicted as Critical, how many actually were?" (high precision = few false alarms)
- **Recall** = "Of all actually Critical tickets, how many did I catch?" (high recall = few missed dangers)
- **F1-score** = Balance between precision and recall (one number summary)
- **Confusion Matrix** = A grid showing exactly where the model gets confused

---

### 💻 Cell 10 — Evaluate Model

**What to do:**
```python
y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)
print(f"🎯 Accuracy: {accuracy*100:.1f}%\n")

severity_names = ["Low", "Medium", "Critical"]
print("📋 Classification Report:")
print(classification_report(y_test, y_pred, target_names=severity_names))

# Confusion matrix
fig, ax = plt.subplots(figsize=(8, 6))
cm = confusion_matrix(y_test, y_pred)
disp = ConfusionMatrixDisplay(cm, display_labels=severity_names)
disp.plot(ax=ax, cmap="Blues", values_format="d")
ax.set_title(f"Confusion Matrix — Accuracy: {accuracy*100:.1f}%", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.show()
```

**📊 Chart: Confusion Matrix**

**How to read it:**
```
              Predicted →
              Low    Med    Crit
Actual Low  [ 620    30      10 ]  ← 620 correct, 40 wrong
Actual Med  [  25   630      15 ]  ← 630 correct, 40 wrong
Actual Crit [   5    20     645 ]  ← 645 correct, 25 wrong
```

- **Diagonal (top-left to bottom-right)** = correct predictions → should be BIG numbers
- **Off-diagonal** = mistakes → should be SMALL numbers
- **Most dangerous mistake**: Critical predicted as Low (bottom-left corner) — a real safety risk being dismissed as unimportant

**What "good" results look like:**

| Metric | Good | Mediocre | Bad |
|---|---|---|---|
| Accuracy | >80% | 65-80% | <65% |
| F1 per class | >0.75 | 0.50-0.75 | <0.50 |
| Critical recall | >0.85 | 0.70-0.85 | <0.70 |

**Interview talking point:**
"My model achieved X% accuracy, with Y% recall on Critical tickets — meaning we catch Y out of 100 dangerous tickets automatically. The remaining Z% go to human review."

---

### 📘 Cell 11 — Feature Importance Explanation Markdown

**What to write:**
Explain that XGBoost tells you **which features mattered most** for its predictions.

This is critically valuable because:
1. It explains **WHY** the model makes decisions (not a black box)
2. It reveals which signals actually predict severity in your data
3. It's one of the most asked-about topics in interviews

---

### 💻 Cell 12 — Feature Importance Chart

**What to do:**
```python
importances = model.feature_importances_
feature_imp = pd.DataFrame({
    "feature": available,
    "importance": importances
}).sort_values("importance", ascending=True)

fig, ax = plt.subplots(figsize=(10, 8))
bars = ax.barh(feature_imp["feature"], feature_imp["importance"],
              color="steelblue", edgecolor="black", linewidth=0.3)

# Highlight top 5
for bar in bars[-5:]:
    bar.set_color("darkorange")

ax.set_title("Feature Importance — What Drives Severity?", fontsize=14, fontweight="bold")
ax.set_xlabel("Importance Score")
plt.tight_layout()
plt.show()

print("\n🏆 Feature Ranking:")
for i, (_, row) in enumerate(feature_imp.iloc[::-1].iterrows(), 1):
    print(f"  {i:2d}. {row['feature']:30s} {row['importance']:.4f}")
```

**📊 Chart: Horizontal Bar Chart — Feature Importance**

**What to infer:**
- If `has_safety_mention` is #1 → "words like fire/smoke/shock are the strongest predictor of Critical"
- If `negative_word_count` is high → "sentiment-like features drive severity classification"
- If `product_name_encoded` is high → "some products are inherently more severe than others"
- If `text_length` is high → "longer complaints tend to be more severe (people write more when angry)"

**If text features dominate** → the complaint text itself is the best severity indicator  
**If metadata features dominate** → the product/component type matters more than what the user writes

---

### 💻 Cell 13 — Save Model

**What to do:**
```python
os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/xgboost_severity_model.pkl")
joblib.dump(available, "models/feature_columns.pkl")

print("✅ Model saved to models/xgboost_severity_model.pkl")
print("✅ Feature list saved to models/feature_columns.pkl")
print(f"\n🔮 Usage:")
print(f"   model = joblib.load('models/xgboost_severity_model.pkl')")
print(f"   features = joblib.load('models/feature_columns.pkl')")
print(f"   prediction = model.predict(new_ticket[features])")
```

**Why save the feature column list?**
When predicting new tickets in production (FastAPI), you need to know WHICH columns the model expects, in WHAT order. If you pass 19 features when the model was trained on 20, it crashes. Saving the feature list prevents this.

**What you're saving:**

| File | Purpose | Used By |
|---|---|---|
| `xgboost_severity_model.pkl` | Trained model for predictions | FastAPI `/predict` endpoint, Dashboard severity predictor tab |
| `feature_columns.pkl` | List of feature names in correct order | FastAPI (ensures new data has same features) |

---

## 🔗 How Classification Connects to Next Steps

| Output | Used By | How |
|---|---|---|
| `xgboost_severity_model.pkl` | FastAPI | New ticket → extract features → model.predict() → return severity |
| Feature importance | Dashboard | Bar chart showing "what drives severity" |
| Confusion matrix | Dashboard | Model performance visualization |
| Accuracy metrics | Claude report | "Our model achieves X% accuracy on severity prediction" |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Including `severity` as a feature | Model memorizes answers. 100% accuracy = useless | Target (`y`) must NOT appear in features (`X`) |
| Not using `stratify=y` | Imbalanced test set gives misleading accuracy | Always stratify when splitting |
| Using `n_estimators=10` | Model is too weak, underfits | Use 100-300. More is generally better (with learning_rate=0.1) |
| Forgetting `random_state=42` | Different results every run, can't reproduce | Always set for reproducibility |
| Evaluating only on accuracy | 90% accuracy could mean "always predicts Low" if 90% of tickets are Low | Always check per-class precision/recall in classification report |
| Not saving feature column list | Production model gets wrong features in wrong order | Always save alongside model |
