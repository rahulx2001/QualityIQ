# AI Product Quality Intelligence Platform — Revised Implementation Plan

## Goal
Build an **interview-ready, portfolio-grade** product quality intelligence platform that demonstrates production-grade ML, NLP, and LLM orchestration, specifically:
1. **Anomaly Detection**: Isolation Forest for identifying zero-day hardware/software defect spikes.
2. **Semantic Root-Cause Clustering**: spaCy NLP parsing + Sentence Transformers + DBSCAN clustering.
3. **Automated Defect Triage**: XGBoost classifier for severity scoring.
4. **Context-Aware AI Summarization**: Claude 3.5 Sonnet API integration with local DuckDB caching + Anthropic native prompt caching to optimize cost and latency.
5. **Aesthetic Control Center**: Premium web command center.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[Raw Support Tickets] --> B[NLP Preprocessor]
    B --> C[Feature Engineering]
    
    subgraph Machine Learning Pipeline
        C --> D[Isolation Forest: Anomaly Spikes]
        C --> E[DBSCAN Clustering: Semantic Root Causes]
        C --> F[XGBoost: Severity Classifier]
    end
    
    subgraph GenAI Orchestration
        E --> G[Claude 3.5 Sonnet Summarizer]
        G --> H[Two-Tier Caching: DuckDB + Anthropic Native]
    end
    
    subgraph Presentation Layer
        D --> I[Command Center Dashboard]
        F --> I
        H --> I
    end
```

---

## ⚙️ Core Component Modules (with Code)

---

### Module 1: Failure Pattern Detection (Isolation Forest)
- **Objective**: Automatically flag statistical anomalies in incoming support ticket volumes.
- **Model**: `sklearn.ensemble.IsolationForest` trained on temporal and metadata-based aggregations.
- **Key Insight**: Identifies manufacturing defects or faulty software update rollouts without requiring labeled data.

**Code — `src/ml/anomaly_detector.py`:**
```python
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

def detect_anomalies(df):
    """
    Detect anomaly days using Isolation Forest on daily ticket aggregations.
    Returns a DataFrame with anomaly labels (-1 = anomaly, 1 = normal).
    """
    # Aggregate daily features
    daily = df.groupby("date").agg(
        ticket_count=("ticket_id", "count"),
        avg_severity_score=("severity_encoded", "mean"),
        unique_products=("product_name", "nunique"),
        unique_components=("component", "nunique"),
        critical_ratio=("severity", lambda x: (x == "Critical").mean()),
    ).reset_index()

    # Features for Isolation Forest
    feature_cols = ["ticket_count", "avg_severity_score", "unique_products",
                    "unique_components", "critical_ratio"]

    # Train Isolation Forest
    iso_forest = IsolationForest(
        n_estimators=200,
        contamination=0.05,   # expect ~5% anomaly days
        random_state=42
    )
    daily["anomaly"] = iso_forest.fit_predict(daily[feature_cols])
    daily["anomaly_score"] = iso_forest.decision_function(daily[feature_cols])

    anomaly_days = daily[daily["anomaly"] == -1]
    print(f"🚨 Detected {len(anomaly_days)} anomaly days out of {len(daily)} total days")
    return daily
```

---

### Module 2: Root Cause Analysis (DBSCAN + Sentence Transformers + spaCy)
- **Objective**: Group text-based support descriptions into cohesive semantic clusters.
- **Workflow**:
  1. Parse descriptions with **spaCy** for lemmatization and entity filtering.
  2. Embed processed text using **Sentence Transformers** (`all-MiniLM-L6-v2`).
  3. Perform density clustering using **DBSCAN** to group similar complaints.

**Code — `src/ml/clustering.py`:**
```python
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import cosine_distances

def cluster_complaints(cleaned_descriptions):
    """
    Embed cleaned text with MiniLM-L6-v2, then cluster with DBSCAN.
    Returns cluster labels for each description.
    """
    # Step 1: Generate dense embeddings (384-dimensional vectors)
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(cleaned_descriptions, show_progress_bar=True, batch_size=64)

    # Step 2: Compute cosine distance matrix
    distance_matrix = cosine_distances(embeddings)

    # Step 3: DBSCAN clustering
    dbscan = DBSCAN(
        eps=0.3,              # maximum cosine distance between neighbors
        min_samples=5,        # minimum cluster size
        metric="precomputed"  # use our pre-computed distance matrix
    )
    cluster_labels = dbscan.fit_predict(distance_matrix)

    n_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
    n_noise = list(cluster_labels).count(-1)
    print(f"📊 Found {n_clusters} clusters, {n_noise} noise points")
    return cluster_labels, embeddings
```

---

### Module 3: Automated Severity Triage (XGBoost)
- **Objective**: Predict incoming ticket severity (Low, Medium, Critical) automatically.
- **Model**: **XGBoost Classifier** trained on engineered text, component, and temporal metadata features (20+ features total).

**Code — `src/ml/severity_classifier.py`:**
```python
import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
import joblib

def train_severity_classifier(features_df):
    """
    Train XGBoost on engineered features to classify severity.
    Saves trained model and label encoders.
    """
    # Encode target
    le = LabelEncoder()
    y = le.fit_transform(features_df["severity"])  # Low=0, Medium=1, Critical=2

    # Drop non-feature columns
    drop_cols = ["ticket_id", "date", "purchase_date", "description",
                 "cleaned_text", "severity"]
    X = features_df.drop(columns=[c for c in drop_cols if c in features_df.columns])

    # Handle remaining categoricals with one-hot encoding
    X = pd.get_dummies(X, drop_first=True)

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train XGBoost
    model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        use_label_encoder=False,
        eval_metric="mlogloss",
        random_state=42
    )
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    # Evaluate
    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    # Save model and encoder
    joblib.dump(model, "models/xgboost_severity.pkl")
    joblib.dump(le, "models/label_encoder.pkl")
    print("✅ Model saved to models/xgboost_severity.pkl")
    return model, le
```

---

### Module 4: AI Issue Summarizer (Claude 3.5 Sonnet + Two-Tier Caching)
- **Objective**: Generate human-readable cluster reports and diagnostic summaries.
- **Two-Tier Caching Strategy**:
  - **Local Tier**: Local DuckDB lookup database hashes prompts to avoid redundant Claude API hits.
  - **Cloud Tier**: Native Anthropic Prompt Caching (`beta` headers) to minimize cost and latency.

**Code — `src/ai/summarizer.py` (with two-tier caching):**
```python
import hashlib
import duckdb
import anthropic

# ─── Tier 1: Local DuckDB Cache ───
def get_local_cache():
    conn = duckdb.connect("data/cache/prompt_cache.duckdb")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cache (
            prompt_hash VARCHAR PRIMARY KEY,
            response TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn

def hash_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()

def check_cache(conn, prompt_hash: str):
    result = conn.execute(
        "SELECT response FROM cache WHERE prompt_hash = ?", [prompt_hash]
    ).fetchone()
    return result[0] if result else None

def save_to_cache(conn, prompt_hash: str, response: str):
    conn.execute(
        "INSERT OR REPLACE INTO cache VALUES (?, ?, CURRENT_TIMESTAMP)",
        [prompt_hash, response]
    )

# ─── Tier 2: Claude API with Anthropic Native Prompt Caching ───
def summarize_cluster(cluster_tickets, system_context):
    """
    Summarize a cluster of tickets using Claude 3.5 Sonnet.
    Uses local cache first, then Anthropic API with prompt caching.
    """
    conn = get_local_cache()

    # Build the prompt
    ticket_text = "\n".join([f"- {t}" for t in cluster_tickets[:50]])
    user_prompt = f"Analyze these support tickets and provide:\n1. Root cause\n2. Affected components\n3. Recommended fix\n\nTickets:\n{ticket_text}"

    # Tier 1: Check local cache
    prompt_hash = hash_prompt(system_context + user_prompt)
    cached = check_cache(conn, prompt_hash)
    if cached:
        print("⚡ Cache hit (local DuckDB)")
        return cached

    # Tier 2: Call Claude with Anthropic native prompt caching
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": system_context,
                "cache_control": {"type": "ephemeral"}  # Anthropic native caching
            }
        ],
        messages=[{"role": "user", "content": user_prompt}]
    )

    result = response.content[0].text

    # Save to local cache for future hits
    save_to_cache(conn, prompt_hash, result)
    print("🌐 API call made, cached locally")
    return result
```

---

### Module 5: Command Center Dashboard (FastAPI + Premium Frontend)
- **Objective**: Present anomalies, defect clusters, severity predictions, and an interactive AI copilot in a premium, glassmorphic UI.

**Code — `dashboard/index.html` (key structure):**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>QualityIQ | RCA Command Center</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="styles.css">
</head>
<body>
    <!-- Sidebar Navigation -->
    <nav class="sidebar">
        <div class="logo">QualityIQ</div>
        <a href="#" class="nav-item active" data-tab="overview">Overview</a>
        <a href="#" class="nav-item" data-tab="anomalies">Anomalies</a>
        <a href="#" class="nav-item" data-tab="clusters">Root Causes</a>
        <a href="#" class="nav-item" data-tab="severity">Severity Triage</a>
    </nav>

    <!-- Main Content -->
    <main class="content">
        <div class="kpi-row">
            <div class="kpi-card">
                <span class="kpi-value" id="total-tickets">10,000</span>
                <span class="kpi-label">Total Tickets</span>
            </div>
            <div class="kpi-card critical">
                <span class="kpi-value" id="anomaly-days">7</span>
                <span class="kpi-label">Anomaly Days</span>
            </div>
            <div class="kpi-card">
                <span class="kpi-value" id="clusters-found">12</span>
                <span class="kpi-label">Root Cause Clusters</span>
            </div>
        </div>

        <!-- Charts Container -->
        <div class="chart-grid" id="charts-container"></div>
    </main>

    <!-- AI Copilot Sidebar -->
    <aside class="copilot-panel" id="copilot">
        <div class="copilot-header">
            <span>AI Copilot</span>
            <small>Powered by Claude</small>
        </div>
        <div class="chat-messages" id="chat-messages"></div>
        <div class="chat-input">
            <input type="text" placeholder="Ask about defect patterns..." id="chat-input">
            <button id="send-btn">Send</button>
        </div>
    </aside>

    <script src="app.js"></script>
</body>
</html>
```

---

## 🗓️ 7-Day Day-by-Day Implementation Schedule

### Day 1: Project Setup & Data Generation
- Initialize environment and dependencies (`requirements.txt`).
- Set up SQLite/DuckDB database structures.
- Generate high-quality synthetically engineered support tickets (10,000+ records).

**Code — `scripts/generate_data.py` (key snippet):**
```python
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)
N = 10000

products = {
    "Refrigerator": ["Compressor", "Thermostat", "PCB", "Door Gasket", "Fan Motor"],
    "Washing Machine": ["Motor", "Drum Bearing", "PCB", "Water Pump", "Door Lock"],
    "TV": ["Display Panel", "Power Board", "Main Board", "Backlight", "Speaker"],
    "Air Conditioner": ["Compressor", "PCB", "Fan Motor", "Capacitor", "Thermostat"],
    "Microwave": ["Magnetron", "Control Board", "Door Switch", "Transformer", "Turntable Motor"],
}

# Generate base tickets
dates = [datetime(2025, 5, 1) + timedelta(days=np.random.randint(0, 90)) for _ in range(N)]
product_names = np.random.choice(list(products.keys()), N)
components = [np.random.choice(products[p]) for p in product_names]
severities = np.random.choice(["Low", "Medium", "Critical"], N, p=[0.4, 0.35, 0.25])
regions = np.random.choice(["North", "South", "East", "West", "Central"], N)

# Plant anomaly spikes on specific dates
spike_dates = [datetime(2025, 5, 15), datetime(2025, 6, 10), datetime(2025, 7, 1)]
# ... (inject 200+ extra tickets on spike dates)

df = pd.DataFrame({
    "ticket_id": range(1, N + 1),
    "date": dates,
    "product_name": product_names,
    "component": components,
    "severity": severities,
    "region": regions,
    # ... more columns
})
df.to_csv("data/raw/tickets.csv", index=False)
print(f"✅ Generated {len(df)} tickets")
```

---

### Day 2: Advanced EDA & Text Preprocessing
- Build the 12-step EDA notebook (`eda.ipynb`) — see **eda_notebook_guide.md** for full cell-by-cell code.
- Build the spaCy + Regex NLP cleaner.

**Code — `src/nlp/preprocessor.py`:**
```python
import re
import spacy
import pandas as pd

nlp = spacy.load("en_core_web_sm")

def clean_text(text):
    """Clean and lemmatize a single text description."""
    # Step 1: Lowercase
    text = text.lower()
    # Step 2: Remove special characters, keep alphanumeric + spaces
    text = re.sub(r"[^a-z0-9\s]", "", text)
    # Step 3: Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()
    # Step 4: spaCy lemmatization + stop word removal
    doc = nlp(text)
    tokens = [token.lemma_ for token in doc if not token.is_stop and len(token.text) > 2]
    return " ".join(tokens)

def preprocess_dataset(input_path, output_path):
    """Process the entire dataset."""
    df = pd.read_csv(input_path)
    df["cleaned_text"] = df["description"].apply(clean_text)
    df.to_csv(output_path, index=False)
    print(f"✅ Preprocessed {len(df)} tickets → {output_path}")
    return df
```

---

### Day 3: Machine Learning Engine (Anomalies & Clusters)
- Build Anomaly Detector using **Isolation Forest** (see Module 1 code above).
- Build Semantic Root-Cause Clusterer using **Sentence Transformers + DBSCAN** (see Module 2 code above).
- Map text clusters to specific defective components.

---

### Day 4: Automated Severity Triage (XGBoost)
- Build the feature engineering pipeline generating 20+ features.

**Code — `src/ml/feature_engineering.py`:**
```python
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder

def engineer_features(df):
    """Build 20+ features from raw ticket data."""
    features = df.copy()

    # ─── Temporal Features ───
    features["product_age_months"] = (
        (pd.to_datetime(features["date"]) - pd.to_datetime(features["purchase_date"])).dt.days / 30
    ).round(1)
    features["day_of_week"] = pd.to_datetime(features["date"]).dt.dayofweek
    features["month"] = pd.to_datetime(features["date"]).dt.month

    # ─── Text Metadata Features ───
    features["desc_char_count"] = features["description"].str.len()
    features["desc_word_count"] = features["description"].str.split().str.len()

    # ─── Aggregation Features (powerful for tree models) ───
    product_counts = features["product_name"].value_counts()
    features["product_ticket_count"] = features["product_name"].map(product_counts)

    component_counts = features["component"].value_counts()
    features["component_ticket_count"] = features["component"].map(component_counts)
    features["component_failure_rate"] = features["component_ticket_count"] / len(features)

    # ─── Product × Severity Ratio ───
    product_severity = features.groupby("product_name")["severity"].apply(
        lambda x: (x == "Critical").mean()
    )
    features["product_critical_ratio"] = features["product_name"].map(product_severity)

    # ─── Label Encode Categoricals ───
    for col in ["product_name", "component", "region", "source"]:
        if col in features.columns:
            le = LabelEncoder()
            features[f"{col}_encoded"] = le.fit_transform(features[col].astype(str))

    print(f"✅ Engineered {features.shape[1]} features from {df.shape[1]} original columns")
    return features
```

- Train the **XGBoost Classifier** (see Module 3 code above).

---

### Day 5: AI Issue Summarizer & Prompt Caching
- Connect Claude 3.5 Sonnet API (see Module 4 code above).
- Implement Two-Tier Prompt Caching: local DuckDB cache + Anthropic native prompt caching.
- Safeguard API endpoints with rate limits and log sanitization.

**Code — Rate Limiting & Log Sanitization:**
```python
import re
import time
from functools import wraps

# ─── Rate Limiter ───
def rate_limit(max_calls=10, period=60):
    """Decorator to limit API calls."""
    calls = []
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            now = time.time()
            calls[:] = [c for c in calls if now - c < period]
            if len(calls) >= max_calls:
                wait = period - (now - calls[0])
                print(f"⏳ Rate limit hit. Waiting {wait:.0f}s...")
                time.sleep(wait)
            calls.append(time.time())
            return func(*args, **kwargs)
        return wrapper
    return decorator

# ─── Log Sanitizer ───
def sanitize_log(message: str) -> str:
    """Remove API keys and sensitive data from log messages."""
    message = re.sub(r"sk-ant-[a-zA-Z0-9-]+", "sk-ant-***REDACTED***", message)
    message = re.sub(r"Bearer\s+[a-zA-Z0-9._-]+", "Bearer ***REDACTED***", message)
    return message
```

---

### Day 6: Command Center Dashboard
- Build the interactive, premium web dashboard (see Module 5 code above).
- Implement charts for anomalies, cluster drill-downs, and real-time AI copilot.
- Style with curated premium HSL themes, glassmorphism, and responsive layouts.

---

### Day 7: End-to-End Validation & Interview Package
- Run full automated tests and scripts.
- Draft the `technical_deepdive.md` documentation.
- Prepare project walkthrough and architecture diagrams.

**Code — `scripts/run_pipeline.py` (end-to-end orchestrator):**
```python
"""
End-to-end pipeline orchestrator.
Run: python scripts/run_pipeline.py
"""
from src.nlp.preprocessor import preprocess_dataset
from src.ml.feature_engineering import engineer_features
from src.ml.anomaly_detector import detect_anomalies
from src.ml.clustering import cluster_complaints
from src.ml.severity_classifier import train_severity_classifier

print("=" * 60)
print("🚀 Quality Intelligence Pipeline — Full Run")
print("=" * 60)

# Step 1: Text Preprocessing
print("\n📝 Step 1: Text Preprocessing...")
df = preprocess_dataset("data/raw/tickets.csv", "data/processed/tickets_cleaned.csv")

# Step 2: Feature Engineering
print("\n⚙️ Step 2: Feature Engineering...")
features_df = engineer_features(df)

# Step 3: Anomaly Detection
print("\n🚨 Step 3: Anomaly Detection (Isolation Forest)...")
daily_anomalies = detect_anomalies(features_df)

# Step 4: Semantic Clustering
print("\n🔗 Step 4: Root-Cause Clustering (DBSCAN)...")
cluster_labels, embeddings = cluster_complaints(df["cleaned_text"].tolist())
features_df["cluster"] = cluster_labels

# Step 5: Severity Classification
print("\n🎯 Step 5: Severity Triage (XGBoost)...")
model, le = train_severity_classifier(features_df)

print("\n" + "=" * 60)
print("✅ Pipeline complete!")
print("=" * 60)
```
