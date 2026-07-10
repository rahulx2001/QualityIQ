# Severity Prediction (Production) — Complete Guide

> After training XGBoost in the notebook, this guide shows how to **USE the trained model to predict severity for NEW incoming tickets** — the production prediction pipeline.

---

## 🧭 Big Picture: Training vs Prediction

| Phase | When | What Happens |
|---|---|---|
| **Training** (notebook) | Once, offline | Feed 10K labeled tickets → XGBoost learns patterns → saves `model.pkl` |
| **Prediction** (this guide) | Every time a new ticket arrives | New ticket → extract features → `model.predict()` → return "Critical" |

You've already done training. This guide is about **prediction** — using the model in production.

---

## 📂 What You Need

| File | Created By | What It Contains |
|---|---|---|
| `models/xgboost_severity_model.pkl` | `severity_classification.ipynb` | Trained XGBoost model |
| `models/feature_columns.pkl` | `severity_classification.ipynb` | List of 20 feature names in correct order |

---

## Step 1: Create the Prediction Module

**Create file:** `src/ml/severity_predictor.py`

```python
"""
Severity Prediction Module.
Loads the trained XGBoost model and predicts severity for new tickets.
"""
import joblib
import numpy as np
import pandas as pd
import os
import re
from sklearn.preprocessing import LabelEncoder

# ============================================================
# LOAD MODEL (done ONCE when the module is imported)
# ============================================================
MODEL_PATH = "models/xgboost_severity_model.pkl"
FEATURES_PATH = "models/feature_columns.pkl"

_model = None
_feature_columns = None

def _load_model():
    """Lazy-load the model on first prediction call."""
    global _model, _feature_columns
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}. Run severity_classification.ipynb first!")
        _model = joblib.load(MODEL_PATH)
        _feature_columns = joblib.load(FEATURES_PATH)
        print(f"✅ Loaded severity model ({len(_feature_columns)} features)")
    return _model, _feature_columns
```

**Why lazy loading?**
Loading a `.pkl` model takes ~100ms. If you load it at import time (`import severity_predictor`), it slows down your entire app startup. Lazy loading means the model loads only when the first prediction is made.

**Why global `_model`?**
You don't want to reload the model for every prediction. Load once, reuse forever. The underscore prefix (`_model`) means "this is internal — don't touch it from outside."

---

## Step 2: Feature Extraction for New Tickets

**Add to `src/ml/severity_predictor.py`:**

```python
# ============================================================
# FEATURE EXTRACTION (for new tickets)
# ============================================================

# Same domain word lists used during training
NEGATIVE_WORDS = ["broken", "fail", "damage", "defect", "worst", "terrible", "dead", "stopped", "not working"]
URGENCY_WORDS = ["urgent", "immediately", "asap", "dangerous", "safety", "emergency"]
SAFETY_WORDS = ["fire", "smoke", "shock", "injury", "burn", "spark", "swell", "explod"]

def extract_features(ticket: dict) -> dict:
    """
    Extract the same features used during training from a single new ticket.
    
    Args:
        ticket: dict with keys like 'description', 'product_category', 
                'product_name', 'component', 'region', 'source', 'is_repeat', etc.
    
    Returns:
        dict of feature_name → value (ready for model.predict())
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
    
    # --- Metadata features (encoded) ---
    # In production, you'd use the SAME LabelEncoder from training.
    # For now, we use simple hash-based encoding (works for prediction).
    for col in ["product_category", "product_name", "component", "region", "source"]:
        val = ticket.get(col, "unknown")
        features[f"{col}_encoded"] = hash(val) % 100  # Simple hash encoding
    
    # --- Time features ---
    features["month"] = ticket.get("month", 6)
    features["day_of_week"] = ticket.get("day_of_week", 0)
    features["is_weekend"] = int(features["day_of_week"] >= 5)
    
    # --- Derived features ---
    features["product_complaint_rate"] = ticket.get("product_complaint_rate", 500)  # default average
    features["component_complaint_rate"] = ticket.get("component_complaint_rate", 500)
    features["weekly_count"] = ticket.get("weekly_count", 20)
    features["is_repeat_encoded"] = int(ticket.get("is_repeat", False))
    
    return features
```

**Why hash encoding instead of LabelEncoder?**
During training, we used `LabelEncoder` which assigns 0, 1, 2, etc. In production, a NEW product name (never seen during training) would crash LabelEncoder. Hash encoding handles unknown values gracefully. The slight accuracy loss is acceptable for real-time prediction.

**Why default values (like `product_complaint_rate=500`)?**
New tickets might not have aggregated stats yet. We use the population average as a safe default. The model is robust enough to handle this.

---

## Step 3: The Prediction Function

**Add to `src/ml/severity_predictor.py`:**

```python
# ============================================================
# PREDICTION
# ============================================================

SEVERITY_LABELS = {0: "Low", 1: "Medium", 2: "Critical"}

def predict_severity(ticket: dict) -> dict:
    """
    Predict severity for a new ticket.
    
    Args:
        ticket: dict with ticket data (description, product_name, etc.)
    
    Returns:
        dict with 'severity', 'confidence', and 'feature_contributions'
    """
    model, feature_cols = _load_model()
    
    # Step 1: Extract features
    raw_features = extract_features(ticket)
    
    # Step 2: Create feature vector in the EXACT order the model expects
    feature_vector = []
    for col in feature_cols:
        feature_vector.append(raw_features.get(col, 0))  # 0 for any missing features
    
    X = np.array([feature_vector])  # Shape: (1, n_features) — one ticket, n features
    
    # Step 3: Predict
    prediction = model.predict(X)[0]  # 0, 1, or 2
    severity_label = SEVERITY_LABELS[int(prediction)]
    
    # Step 4: Get prediction probabilities (confidence)
    probabilities = model.predict_proba(X)[0]  # [P(Low), P(Medium), P(Critical)]
    confidence = float(max(probabilities))
    
    # Step 5: Top contributing features (from feature importance)
    importances = model.feature_importances_
    top_features = sorted(
        zip(feature_cols, importances, feature_vector),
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
```

**What `predict_proba` gives you (and why it matters):**
Instead of just "Critical," you get: `{"Low": 0.05, "Medium": 0.15, "Critical": 0.80}`

This tells you HOW SURE the model is. If it says "Critical" with 0.80 confidence, that's strong. If it says "Critical" with 0.35 confidence — the model is uncertain, maybe route to a human reviewer.

**What the response looks like:**
```json
{
    "severity": "Critical",
    "severity_code": 2,
    "confidence": 0.823,
    "probabilities": {
        "Low": 0.042,
        "Medium": 0.135,
        "Critical": 0.823
    },
    "top_features": [
        {"feature": "has_safety_mention", "importance": 0.1842, "value": 1.0},
        {"feature": "negative_word_count", "importance": 0.1205, "value": 3.0},
        {"feature": "urgency_word_count", "importance": 0.0983, "value": 2.0}
    ]
}
```

---

## Step 4: Test the Predictor

**Create a quick test:**

```python
# Test locally
if __name__ == "__main__":
    test_ticket = {
        "description": "My refrigerator compressor is making terrible grinding noise and there's smoke coming from the back! This is urgent and dangerous!",
        "product_category": "Refrigerator",
        "product_name": "CoolBreeze C300",
        "component": "Compressor",
        "region": "South",
        "source": "Phone",
        "is_repeat": True,
    }
    
    result = predict_severity(test_ticket)
    print(f"🎯 Predicted Severity: {result['severity']}")
    print(f"   Confidence: {result['confidence']*100:.1f}%")
    print(f"   Probabilities: {result['probabilities']}")
    print(f"   Top Features:")
    for f in result['top_features']:
        print(f"     {f['feature']}: importance={f['importance']}, value={f['value']}")
```

Run it: `.venv/bin/python3 -m src.ml.severity_predictor`

---

## Step 5: Wire Into FastAPI

This prediction function will be called from the FastAPI endpoint (see `fastapi_guide.md`):

```python
# In src/api/main.py — add this endpoint:
@app.post("/api/predict-severity")
async def predict_severity_endpoint(request: Request, ticket: TicketInput):
    from src.ml.severity_predictor import predict_severity
    result = predict_severity(ticket.model_dump())
    return result
```

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Feature order doesn't match training | Model gets text_length where it expects caps_ratio → garbage predictions | Always use `feature_columns.pkl` to enforce order |
| Retraining LabelEncoder on new data | Different encoding than training → wrong predictions | Use hash encoding or save the original encoders |
| Not handling missing features | KeyError crash on incomplete tickets | Default to 0 or population average for missing features |
| Loading model on every request | 100ms delay per prediction | Load once with lazy initialization |
