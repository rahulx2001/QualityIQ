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

## ⚙️ Core Component Modules

### Module 1: Failure Pattern Detection (Isolation Forest)
- **Objective**: Automatically flag statistical anomalies in incoming support ticket volumes.
- **Model**: `sklearn.ensemble.IsolationForest` trained on temporal and metadata-based aggregations.
- **Key Insight**: Identifies manufacturing defects or faulty software update rollouts without requiring labeled data.

### Module 2: Root Cause Analysis (DBSCAN + Sentence Transformers + spaCy)
- **Objective**: Group text-based support descriptions into cohesive semantic clusters.
- **Workflow**:
  1. Parse descriptions with **spaCy** for lemmatization and entity filtering.
  2. Embed processed text using **Sentence Transformers** (`all-MiniLM-L6-v2`).
  3. Perform density clustering using **DBSCAN** to group similar complaints (e.g., "refrigerator door does not latch" and "gasket not closing properly").

### Module 3: Automated Severity Triage (XGBoost)
- **Objective**: Predict incoming ticket severity (Low, Medium, Critical) automatically.
- **Model**: **XGBoost Classifier** trained on engineered text, component, and temporal metadata features (20+ features total).

### Module 4: AI Issue Summarizer (Claude 3.5 Sonnet + Two-Tier Caching)
- **Objective**: Generate human-readable cluster reports and diagnostic summaries.
- **Two-Tier Caching Strategy**:
  - **Local Tier**: Local DuckDB lookup database hashes prompts to avoid redundant Claude API hits.
  - **Cloud Tier**: Native Anthropic Prompt Caching (`beta` headers) to minimize cost and latency for recurring high-volume system context.

### Module 5: Command Center Dashboard (FastAPI + Premium Frontend)
- **Objective**: Present anomalies, defect clusters, severity predictions, and an interactive AI copilot in a premium, glassmorphic UI.

---

## 🗓️ 7-Day Day-by-Day Implementation Schedule

### Day 1: Project Setup & Data Generation
- Initialize environment and dependencies (`requirements.txt`).
- Set up SQLite/DuckDB database structures.
- Generate high-quality synthetically engineered support tickets (10,000+ records) with pre-planted defect anomalies and semantic issue clusters.

### Day 2: Advanced EDA & Text Preprocessing
- Build the 12-step EDA notebook (`eda.ipynb`).
- Visualize severity, products, components, regions, and temporal spikes.
- Build the spaCy + Regex NLP cleaner (`src/nlp/preprocessor.py`).

### Day 3: Machine Learning Engine (Anomalies & Clusters)
- Build the Anomaly Detector (`src/ml/anomaly_detector.py`) using **Isolation Forest**.
- Build the Semantic Root-Cause Clusterer (`src/ml/clustering.py`) using **Sentence Transformers** + **DBSCAN**.
- Map text clusters to specific defective components.

### Day 4: Automated Severity Triage (XGBoost)
- Build the feature engineering pipeline (`src/ml/feature_engineering.py`) generating 20+ features.
- Train the **XGBoost Classifier** (`src/ml/severity_classifier.py`) to predict Low, Medium, and Critical severities.
- Save trained models and preprocessing encoders.

### Day 5: AI Issue Summarizer & Prompt Caching
- Connect the Claude 3.5 Sonnet API for cluster summarization and report generation.
- Implement **Two-Tier Prompt Caching**: local DuckDB cache + Anthropic native prompt caching.
- Safeguard API endpoints with rate limits and log sanitization.

### Day 6: Command Center Dashboard
- Build the interactive, premium web dashboard (`dashboard/app.py`).
- Implement charts for anomalies, cluster drill-downs, and real-time AI copilot.
- Style with curated premium HSL themes, glassmorphism, and responsive layouts.

### Day 7: End-to-End Validation & Interview Package
- Run full automated tests and scripts.
- Draft the `technical_deepdive.md` documentation.
- Prepare project walkthrough and architecture diagrams.
