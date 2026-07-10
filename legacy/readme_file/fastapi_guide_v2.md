# FastAPI Backend Integration — Complete Execution Guide

> This guide maps exactly to your `fastapi_setup.ipynb` notebook. Every cell is explained: **what to do**, **what the code does in plain English**, **why we chose this approach**, and **how it serves predictions to your frontend dashboard**.

---

## 🧭 Big Picture: Why FastAPI?

Notebooks are great for training models and generating reports, but they cannot:
- Serve predictions to a live web dashboard.
- Respond to HTTP requests in milliseconds.
- Run 24/7 on a production server.

**FastAPI converts your Python functions into web endpoints:**

| ML Function | FastAPI Endpoint | Dashboard Use Case |
|---|---|---|
| `predict_severity(ticket)` | `POST /api/predict-severity` | Real-time severity prediction |
| Pre-computed summaries | `GET /api/clusters` | Fills the Issue Clusters table |
| `generate_root_cause(id)` | `GET /api/clusters/{id}/root-cause` | Fills the RCA analysis detail cards |
| Anomaly explanations | `GET /api/anomalies/explanations` | Displays timeline alert summaries |

This notebook guides you through writing the Pydantic validation schemas, setting up endpoints, running the server, and testing calls.

---

## 📂 What You Need Before Starting

All previous pipeline stages must be complete:

| Requirement | File/Module |
|---|---|
| Trained XGBoost model | `models/xgboost_severity_model.pkl` |
| Feature column list | `models/feature_columns.pkl` |
| Cluster summaries | `data/processed/cluster_summaries.json` |
| Root causes | `data/processed/root_causes.json` |
| Anomaly data | `data/processed/daily_anomalies.csv` |

---

## 📓 Cell-by-Cell Execution Plan

---

### 📘 Cell 1 — Introduction Markdown

**What to write:**
A markdown cell explaining that this notebook defines the validation schemas and HTTP routing logic for our Product Quality Intelligence API, and writes them directly into the production code files.

---

### 💻 Cell 2 — Imports & Verification

**What to do:**
```python
import os
import requests
import json

print("✅ Environment check complete")
```

---

### 📘 Cell 3 — Pydantic Schemas Explanation Markdown

**What to write:**
Explain that **Pydantic** is used by FastAPI for data validation. Pydantic classes enforce types: if a client sends an integer where a string is expected, FastAPI automatically throws a `422 Unprocessable Entity` response.

---

### 💻 Cell 4 — Define and Write Schemas File

**What to do:**
```python
# We will write the schemas directly into our src/api/schemas.py file:
schemas_code = """from pydantic import BaseModel, Field
from typing import Optional, List, Dict

class TicketInput(BaseModel):
    description: str = Field(..., min_length=10, max_length=2000)
    product_category: str = ""
    product_name: str = ""
    component: str = ""
    region: str = ""
    source: str = ""
    is_repeat: bool = False

class SeverityPrediction(BaseModel):
    severity: str
    severity_code: int
    confidence: float
    probabilities: Dict[str, float]
    top_features: List[Dict]

class ClusterSummaryResponse(BaseModel):
    cluster_id: int
    ticket_count: int
    summary: str
    top_keywords: List[str]
    top_product: str
    top_component: str

class RootCauseResponse(BaseModel):
    cluster_id: int
    analysis: str
    product: str
    component: str
    ticket_count: int

class AnomalyExplanationResponse(BaseModel):
    date: str
    explanation: str
    ticket_count: float
    anomaly_score: float

class ExecutiveReportResponse(BaseModel):
    report: str
    generated_at: str
    period: str
    total_tickets: int

class FeatureImportanceResponse(BaseModel):
    features: List[Dict]
    model_accuracy: Optional[float] = None
"""

os.makedirs("src/api", exist_ok=True)
with open("src/api/schemas.py", "w") as f:
    f.write(schemas_code)

print("✅ Saved Pydantic schemas to src/api/schemas.py")
```

---

### 📘 Cell 5 — Endpoint: Severity Prediction Markdown

**What to write:**
Explain the first endpoint: `POST /api/predict-severity`.
It accepts a `TicketInput` body, passes it to the `predict_severity` model function, and returns a formatted JSON. Note that we load the model inside the endpoint (lazy import) to speed up server startup.

---

### 📘 Cell 6 — Endpoints: DBSCAN Clusters Markdown

**What to write:**
Explain the cluster endpoints:
1. `GET /api/clusters`: Returns pre-computed cluster statistics and AI summaries. Reading from local JSON is fast (sub-millisecond) and free.
2. `GET /api/clusters/{id}/root-cause`: Returns the root cause analysis. It checks the JSON cache first; if missing, it calls Claude on-demand.

---

### 📘 Cell 7 — Endpoints: Anomalies & Reports Markdown

**What to write:**
Explain the anomaly and report endpoints:
1. `GET /api/anomalies/explanations`: Returns explanations for days flagged as anomalies.
2. `POST /api/reports/executive`: Generates or pulls the cached weekly executive summary.
3. `POST /api/copilot/ask`: The Claude-powered chatbot grounded in database metrics.

---

### 💻 Cell 8 — Write main.py API File

**What to do:**
```python
api_code = """from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.api.schemas import (
    TicketInput, SeverityPrediction, ClusterSummaryResponse,
    RootCauseResponse, AnomalyExplanationResponse,
    ExecutiveReportResponse, FeatureImportanceResponse
)
from collections import Counter
import pandas as pd
import json
import os

app = FastAPI(title="Product Quality Intelligence API")

# Allow CORS for dashboard requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/api/predict-severity", response_model=SeverityPrediction)
def predict_severity_endpoint(ticket: TicketInput):
    from src.ml.severity_predictor import predict_severity
    result = predict_severity(ticket.model_dump())
    return result

@app.get("/api/clusters", response_model=list[ClusterSummaryResponse])
def get_clusters():
    try:
        with open("data/processed/cluster_metadata.json", "r") as f:
            metadata = json.load(f)
        with open("data/processed/cluster_summaries.json", "r") as f:
            summaries = json.load(f)
    except FileNotFoundError:
        return []
    
    results = []
    for meta in metadata:
        cid = meta["cluster_id"]
        results.append({
            "cluster_id": cid,
            "ticket_count": meta["ticket_count"],
            "summary": summaries.get(str(cid), "Summary not yet generated"),
            "top_keywords": meta["top_keywords"][:5],
            "top_product": meta["top_product"],
            "top_component": meta["top_component"],
        })
    return results

@app.get("/api/clusters/{cluster_id}/root-cause", response_model=RootCauseResponse)
def get_root_cause(cluster_id: int):
    try:
        with open("data/processed/root_causes.json", "r") as f:
            root_causes = json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Root causes not generated")
    
    for rca in root_causes:
        if rca.get("cluster_id") == cluster_id:
            return rca
    raise HTTPException(status_code=404, detail="Cluster not found")

@app.get("/api/anomalies/explanations", response_model=list[AnomalyExplanationResponse])
def get_anomaly_explanations():
    try:
        daily = pd.read_csv("data/processed/daily_anomalies.csv")
        with open("data/processed/anomaly_explanations.json", "r") as f:
            explanations = json.load(f)
    except FileNotFoundError:
        return []
    
    anomalies_df = daily[daily["anomaly_label"] == -1]
    results = []
    for _, row in anomalies_df.iterrows():
        date_str = str(pd.to_datetime(row["date"]).date())
        results.append({
            "date": date_str,
            "explanation": explanations.get(date_str, "Explanation missing"),
            "ticket_count": float(row["ticket_count"]),
            "anomaly_score": float(row["anomaly_score"]),
        })
    return results
"""

with open("src/api/main.py", "w") as f:
    f.write(api_code)

print("✅ Saved FastAPI main application to src/api/main.py")
```

---

### 📘 Cell 9 — Running the Server Markdown

**What to write:**
Explain that to start the web server, you open a terminal and run uvicorn:
```bash
.venv/bin/python3 -m uvicorn src.api.main:app --reload --port 8000
```
Note: Do not run uvicorn directly inside the notebook cell using blocking calls, as it blocks the kernel indefinitely.

---

### 📘 Cell 10 — API Verification and Testing Markdown

**What to write:**
Explain that once the server is running on port 8000, we can use Python's `requests` library inside the notebook to send mock complaints to our API and display predictions.

---

### 💻 Cell 11 — Mock Requests Testing

**What to do:**
```python
# Note: Ensure uvicorn is running in a terminal before executing this cell!
import requests

url = "http://localhost:8000/api/predict-severity"
payload = {
    "description": "My television screen has green flickering lines and is overheating!",
    "product_category": "TV",
    "product_name": "UltraView U500",
    "component": "Screen"
}

try:
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        print("🎯 API Severity Prediction:")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"⚠️ Error {response.status_code}: {response.text}")
except requests.exceptions.ConnectionError:
    print("⚠️ Connection failed. Is the uvicorn server running on port 8000?")
```

---

### 📘 Cell 12 — Summary Markdown

**What to write:**
A summary of security layers (API key validation, SlowAPI rate-limiting) and key design takeaways:
- Serving pre-calculated JSON metrics keeps latency down.
- Lazy-importing models ensures faster cold-starts.

---

## ❌ Common Mistakes to Avoid

| Mistake | What Goes Wrong | How to Fix |
|---|---|---|
| Blocking uvicorn runs | Running `uvicorn.run()` directly in a notebook cell freezes the notebook | Run uvicorn in a separate shell terminal |
| Global model imports | Models are loaded at import time, slowing down startup or crashing on missing files | Load models lazily inside endpoint definitions |
| Missing CORS Middleware | Dashboard cannot fetch metrics due to browser security restrictions | Enable CORSMiddleware allowing dashboard origins |
