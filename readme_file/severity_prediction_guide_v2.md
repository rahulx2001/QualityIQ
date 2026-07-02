# Severity Prediction (Production) — Complete Execution Guide

> This guide maps exactly to your `severity_prediction.ipynb` notebook. Every cell is explained: **what to do**, **what the code means in plain English**, **why we chose this approach**, **what to infer**, and **how it connects to the FastAPI deployment**.

---

## 🧭 Big Picture: Training vs Prediction

Before coding, let's understand why this notebook is separate from the classifier training notebook:

| Phase | When | What Happens |
|---|---|---|
| **Training** (`severity_classification.ipynb`) | Once, offline | Feed 10K labeled tickets → XGBoost learns patterns → saves `model.pkl` |
| **Prediction** (THIS notebook) | Every time a new ticket arrives | New ticket → extract features → `model.predict()` → return "Critical" |

In production, new tickets arrive one by one as raw text (not clean numbers). This notebook builds the **feature extraction** and **inference** pipelines that FastAPI will use to serve real-time predictions.

---

## 📂 What You Need Before Starting

| File | Created By | What It Contains |
|---|---|---|
| `models/xgboost_severity_model.pkl` | `severity_classification.ipynb` | Trained XGBoost model |
| `models/feature_columns.pkl` | `severity_classification.ipynb` | List of 20 feature names in correct order |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
A markdown cell explaining that this notebook builds the production prediction pipeline. It loads the trained XGBoost model and feature column checklist, defines a real-time feature extractor, and verifies predictions on sample complaints.

**Why:**
Evaluators in interviews want to see clean structure. Starting with an introductory cell explaining the separation between training and inference demonstrates production-grade machine learning practices.

---

### 💻 Cell 2 — Imports & Setup

**What to do:**
```python
import joblib
import numpy as np
import pandas as pd
import os

print("✅ Imports successful")
```

**Why these libraries and not others?**

| Library | Why we use it | Why not the alternative? |
|---|---|---|
| `joblib` | Fast serialization of models containing numpy arrays | `pickle` works but is slower for heavy numeric models |
| `numpy` | Array manipulation for creating model input vectors | Standard list operations are slower and lack mathematical methods |
| `pandas` | Mocking tabular data structures if needed | Dict structures are fine, but pandas handles type checking well |

---

### 📘 Cell 3 — Loading the Model Markdown

**What to write:**
Explain that we load our saved model and feature list. Note that we use **lazy loading** in production so the model loads only once and stays in memory rather than reloading for every incoming ticket.

---

### 💻 Cell 4 — Load Model & Feature Checklist

**What to do:**
```python
MODEL_PATH = "models/xgboost_severity_model.pkl"
FEATURES_PATH = "models/feature_columns.pkl"

if not os.path.exists(MODEL_PATH):
    print("⚠️ Model not found! Run severity_classification.ipynb first.")
else:
    model = joblib.load(MODEL_PATH)
    feature_columns = joblib.load(FEATURES_PATH)
    print(f"✅ Loaded model with {len(feature_columns)} features:")
    for i, col in enumerate(feature_columns, 1):
        print(f"   {i:2d}. {col}")
```

**What to infer:**
- We load the list of 20 feature columns in the exact order the model expects.
- If this order is violated (e.g. text_length gets passed to caps_ratio), the model will return nonsense predictions.

**Why not hardcode feature names?**
If you update feature engineering later and add a feature, hardcoded lists will break. Loading `feature_columns.pkl` dynamically keeps the code self-healing.

---

### 📘 Cell 5 — Feature Extraction Explanation Markdown

**What to write:**
Explain that a new ticket only contains raw fields like `description`, `product_name`, etc. We must run the exact same feature engineering transformations on the raw input as we did during model training.

**Explain the difference in metadata encoding:**
During training, we used `LabelEncoder` to convert names to numbers. However, in production, a new category (e.g. a brand new product name) would crash `LabelEncoder`. To prevent this, we use **hash encoding** (`hash(val) % 100`) as a fallback to handle unexpected strings gracefully without crashing.

---

### 💻 Cell 6 — Feature Extraction Function

**What to do:**
```python
# Same word lists used during training
NEGATIVE_WORDS = ["broken", "fail", "damage", "defect", "worst", "terrible", "dead", "stopped", "not working"]
URGENCY_WORDS = ["urgent", "immediately", "asap", "dangerous", "safety", "emergency"]
SAFETY_WORDS = ["fire", "smoke", "shock", "injury", "burn", "spark", "swell", "explod"]

def extract_features(ticket: dict) -> dict:
    """
    Extract the SAME features used during training from a single new ticket.
    
    Args:
        ticket: dict with keys like 'description', 'product_name', etc.
    
    Returns:
        dict of feature_name → value
    """
    description = ticket.get("description", "")
    desc_lower = description.lower()
    
    features = {}
    
    # --- Text features ---
    features["text_length"] = len(description)
    features["word_count"] = len(description.split())
    features["exclamation_count"] = description.count("!")
    features["question_count"] = description.count("?")
    features["caps_ratio"] = sum(1 for c in description if c.isupper()) / max(len(description), 1)
    features["negative_word_count"] = sum(1 for w in NEGATIVE_WORDS if w in desc_lower)
    features["urgency_word_count"] = sum(1 for w in URGENCY_WORDS if w in desc_lower)
    features["has_safety_mention"] = int(any(w in desc_lower for w in SAFETY_WORDS))
    
    # --- Metadata features (hash-encoded for production) ---
    for col in ["product_category", "product_name", "component", "region", "source"]:
        val = ticket.get(col, "unknown")
        features[f"{col}_encoded"] = hash(val) % 100
    
    # --- Time features ---
    features["month"] = ticket.get("month", 6)
    features["day_of_week"] = ticket.get("day_of_week", 0)
    features["is_weekend"] = int(features["day_of_week"] >= 5)
    
    # --- Derived features (defaults = population average) ---
    features["product_complaint_rate"] = ticket.get("product_complaint_rate", 500)
    features["component_complaint_rate"] = ticket.get("component_complaint_rate", 500)
    features["weekly_count"] = ticket.get("weekly_count", 20)
    features["is_repeat_encoded"] = int(ticket.get("is_repeat", False))
    
    return features

print("✅ extract_features() defined")
```

**Why default values like `product_complaint_rate=500`?**
If a new product is added, we don't have historical complaint volumes for it yet. Using the average population rate as a fallback prevents the model from failing or choking on `NaN` values.

---

### 📘 Cell 7 — Prediction Function Explanation Markdown

**What to write:**
Explain that the prediction function should take a raw ticket dictionary, extract features, align them with the model's feature checklist, and run prediction. 

**Highlight what information we return:**
Instead of just returning a hard class label (0, 1, 2), we use `predict_proba` to return **confidence levels** for each class, along with the **top contributing features** using feature importance. This makes the model explainable.

---

### 💻 Cell 8 — The Prediction Function

**What to do:**
```python
SEVERITY_LABELS = {0: "Low", 1: "Medium", 2: "Critical"}

def predict_severity(ticket: dict) -> dict:
    """
    Predict severity for a new ticket.
    Returns dict with severity, confidence, probabilities, and top contributing features.
    """
    # Step 1: Extract features
    raw_features = extract_features(ticket)
    
    # Step 2: Create feature vector in EXACT order the model expects
    feature_vector = [raw_features.get(col, 0) for col in feature_columns]
    X = np.array([feature_vector])  # Shape: (1, n_features)
    
    # Step 3: Predict class
    prediction = model.predict(X)[0]
    severity_label = SEVERITY_LABELS[int(prediction)]
    
    # Step 4: Get probabilities (confidence)
    probabilities = model.predict_proba(X)[0]
    confidence = float(max(probabilities))
    
    # Step 5: Top contributing features
    importances = model.feature_importances_
    top_features = sorted(
        zip(feature_columns, importances, feature_vector),
        key=lambda x: x[1], reverse=True
    )[:5]
    
    return {
        "severity": severity_label,
        "severity_code": int(prediction),
        "confidence": round(confidence, 3),
        "probabilities": {
            "Low": round(float(probabilities[0]), 3),
            "Medium": round(float(probabilities[1]), 3),
            "Critical": round(float(probabilities[2]), 3),
        },
        "top_features": [
            {"feature": name, "importance": round(float(imp), 4), "value": float(val)}
            for name, imp, val in top_features
        ],
    }

print("✅ predict_severity() defined")
```

**Why return confidence scores?**
If the model predicts "Critical" with 38% probability, it is highly uncertain. In production, we can route low-confidence predictions to human agents for QA, while auto-routing high-confidence predictions (e.g. 90%+) automatically.

---

### 📘 Cell 9 — Test Scenarios Markdown

**What to write:**
Explain that we will verify our predictor using three test scenarios:
1. **Critical Safety Ticket**: Fills description with urgency words, safety mentions, and exclamation marks.
2. **Low Severity Ticket**: Standard informational issue.
3. **Medium Severity Ticket**: Mechanical failure without safety hazards.

---

### 💻 Cell 10 — Verification

**What to do:**
```python
test_critical = {
    "description": "My refrigerator compressor is making terrible grinding noise and there is SMOKE coming from the back! This is urgent and dangerous! Fire hazard!",
    "product_category": "Refrigerator",
    "product_name": "CoolBreeze C300",
    "component": "Compressor",
    "region": "South",
    "source": "Phone",
    "is_repeat": True,
}

test_low = {
    "description": "The timer display shows wrong time. Minor issue.",
    "product_category": "Microwave",
    "product_name": "QuickHeat Q100",
    "component": "Display",
    "region": "North",
    "source": "Email",
    "is_repeat": False,
}

test_medium = {
    "description": "Washing machine drum is making loud rattling noise during spin cycle. Very annoying. Purchased 3 months ago and already broken!",
    "product_category": "WashingMachine",
    "product_name": "SmartWash S200",
    "component": "Motor",
    "region": "West",
    "source": "App",
    "is_repeat": False,
}

for name, ticket in [("CRITICAL test", test_critical), ("LOW test", test_low), ("MEDIUM test", test_medium)]:
    result = predict_severity(ticket)
    print(f"{'='*60}")
    print(f"📝 {name}")
    print(f"   Text: \"{ticket['description'][:80]}...\"")
    print(f"   🎯 Predicted: {result['severity']} (confidence: {result['confidence']*100:.1f}%)")
    print(f"   📊 Probabilities: Low={result['probabilities']['Low']:.2f}, "
          f"Med={result['probabilities']['Medium']:.2f}, "
          f"Crit={result['probabilities']['Critical']:.2f}")
    print(f"   🔑 Top features:")
    for f in result['top_features'][:3]:
        print(f"      {f['feature']}: importance={f['importance']}, value={f['value']}")
    print()
```

**What to infer:**
- The critical ticket should be classified as "Critical" with high confidence.
- Under top features, `has_safety_mention` should show `1.0` and `negative_word_count` should show a high value, validating that our feature extractor is feeding correct cues to the tree models.

---

### 📘 Cell 11 — Summary Markdown

**What to write:**
A summary table of our prediction pipeline outputs:

| Output Function | Purpose | Used By |
|---|---|---|
| `extract_features()` | Transforms raw ticket dictionaries to feature vectors | FastAPI prediction endpoints |
| `predict_severity()` | Feeds feature vector to XGBoost and returns structured JSON | FastAPI web requests |

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Retraining LabelEncoders | Different encoder mappings in production lead to wrong predictions | Use hash-based encoding or save/reload the original encoders |
| Wrong feature order | Model gets `caps_ratio` in place of `text_length` leading to garbage classifications | Enforce feature order using the loaded `feature_columns.pkl` checklist |
| Unhandled key errors | Incomplete new ticket forms crash the extractor | Use `.get(key, default)` instead of direct dictionary indexing |
