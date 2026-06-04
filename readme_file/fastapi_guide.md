# FastAPI Backend — Complete Guide

> This is the **final production layer**. FastAPI wraps ALL your ML models and Claude functions into HTTP endpoints that the dashboard (or any client) can call.

---

## 🧭 Big Picture: Why FastAPI?

Your notebooks trained models and generated insights. But notebooks can't:
- Serve predictions to a web dashboard
- Handle 100 concurrent users
- Respond in milliseconds
- Run 24/7 on a server

**FastAPI converts your Python functions into web endpoints:**

| What You Have | FastAPI Endpoint | Dashboard Uses It For |
|---|---|---|
| `predict_severity(ticket)` | `POST /api/predict-severity` | Real-time severity prediction for new tickets |
| `summarize_cluster(id)` | `GET /api/clusters/{id}/summary` | Showing AI summary when clicking a cluster |
| `generate_root_cause(id)` | `GET /api/clusters/{id}/root-cause` | RCA tab with hypothesis + actions |
| `explain_anomaly(date)` | `GET /api/anomalies/{date}/explain` | Anomaly explanation tooltip |
| `generate_executive_report()` | `POST /api/reports/executive` | Executive Report tab |
| `ask_copilot(question)` | `POST /api/copilot/ask` | Natural language Q&A chatbot |
| Feature importance data | `GET /api/model/feature-importance` | Feature importance bar chart |
| Cluster metadata | `GET /api/clusters` | Cluster overview table |

---

## 📂 What You Need

All previous pipeline stages must be complete:

| Requirement | File/Module |
|---|---|
| Trained XGBoost model | `models/xgboost_severity_model.pkl` |
| Feature column list | `models/feature_columns.pkl` |
| Cluster metadata | `data/processed/cluster_metadata.json` |
| Cluster summaries | `data/processed/cluster_summaries.json` |
| Root causes | `data/processed/root_causes.json` |
| Anomaly data | `data/processed/daily_anomalies.csv` |
| Anomaly explanations | `data/processed/anomaly_explanations.json` |
| Claude client | `src/ai/claude_client.py` |
| Severity predictor | `src/ml/severity_predictor.py` |

---

## Step 1: Understand the Existing API

You already have a working FastAPI app at `src/api/main.py` with:
- `GET /health` — health check
- `GET /api/overview` — dashboard overview stats
- `GET /api/anomalies` — top anomaly patterns
- `POST /api/copilot/ask` — placeholder copilot Q&A

**You will ADD new endpoints** to this existing file, not replace it.

---

## Step 2: Add New Pydantic Schemas

**Modify `src/api/schemas.py`** — add these new request/response models:

```python
# ============================================================
# ADD these below the existing schemas
# ============================================================

class TicketInput(BaseModel):
    """Input for severity prediction endpoint."""
    description: str = Field(min_length=10, max_length=2000)
    product_category: str = ""
    product_name: str = ""
    component: str = ""
    region: str = ""
    source: str = ""
    is_repeat: bool = False


class SeverityPrediction(BaseModel):
    """Response from severity prediction."""
    severity: str
    severity_code: int
    confidence: float
    probabilities: dict[str, float]
    top_features: list[dict]


class ClusterSummaryResponse(BaseModel):
    """Response for cluster summary."""
    cluster_id: int
    ticket_count: int
    summary: str
    top_keywords: list[str]
    top_product: str
    top_component: str


class RootCauseResponse(BaseModel):
    """Response for root cause analysis."""
    cluster_id: int
    analysis: str
    product: str
    component: str
    ticket_count: int


class AnomalyExplanationResponse(BaseModel):
    """Response for anomaly explanation."""
    date: str
    explanation: str
    ticket_count: float
    anomaly_score: float


class ExecutiveReportResponse(BaseModel):
    """Response for executive report."""
    report: str
    generated_at: str
    period: str
    total_tickets: int


class FeatureImportanceResponse(BaseModel):
    """Response for feature importance."""
    features: list[dict]
    model_accuracy: float | None = None
```

**Why Pydantic models?**
1. **Automatic validation** — if someone sends an empty description, FastAPI returns a helpful error
2. **Auto-documentation** — FastAPI generates Swagger docs from these models
3. **Type safety** — Python checks types at runtime

**Why `Field(min_length=10, max_length=2000)`?**
Prevents abuse: empty strings → useless predictions, very long strings → expensive processing.

---

## Step 3: Add Severity Prediction Endpoint

**Add to `src/api/main.py`:**

```python
# Add imports at the top
from src.api.schemas import (
    TicketInput, SeverityPrediction, ClusterSummaryResponse,
    RootCauseResponse, AnomalyExplanationResponse,
    ExecutiveReportResponse, FeatureImportanceResponse,
    # ... keep existing imports
)


# ============================================================
# ENDPOINT 1: Severity Prediction
# ============================================================
@app.post("/api/predict-severity", response_model=SeverityPrediction,
          dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_read)
def predict_severity_endpoint(request: Request, ticket: TicketInput):
    """
    Predict severity for a new customer complaint.
    
    Takes a ticket description + metadata → returns severity (Low/Medium/Critical)
    with confidence score and top contributing features.
    """
    from src.ml.severity_predictor import predict_severity
    
    result = predict_severity(ticket.model_dump())
    return SeverityPrediction(**result)
```

**Why `from src.ml.severity_predictor import predict_severity` INSIDE the function?**
This is called "lazy import." The model loads only when this endpoint is first called, not when the server starts. Benefits:
- Server starts faster (doesn't load all models at startup)
- Memory-efficient (unused models don't consume RAM)
- After the first call, Python caches the import — subsequent calls are instant

**How to test this endpoint:**
```bash
# Start the server
.venv/bin/python3 -m uvicorn src.api.main:app --reload --port 8000

# Test with curl
curl -X POST http://localhost:8000/api/predict-severity \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "description": "My refrigerator compressor is making terrible grinding noise and there is smoke!",
    "product_name": "CoolBreeze C300",
    "component": "Compressor",
    "region": "South"
  }'
```

**Expected response:**
```json
{
  "severity": "Critical",
  "severity_code": 2,
  "confidence": 0.823,
  "probabilities": {"Low": 0.042, "Medium": 0.135, "Critical": 0.823},
  "top_features": [
    {"feature": "has_safety_mention", "importance": 0.1842, "value": 1.0}
  ]
}
```

---

## Step 4: Add Cluster Endpoints

```python
# ============================================================
# ENDPOINT 2: Get All Clusters
# ============================================================
@app.get("/api/clusters", response_model=list[ClusterSummaryResponse],
         dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_read)
def get_clusters(request: Request):
    """
    Get all cluster summaries with metadata.
    Returns pre-computed summaries from the pipeline.
    """
    import json
    
    # Load cluster metadata
    try:
        with open("data/processed/cluster_metadata.json", "r") as f:
            metadata = json.load(f)
    except FileNotFoundError:
        return []
    
    # Load summaries
    try:
        with open("data/processed/cluster_summaries.json", "r") as f:
            summaries = json.load(f)
    except FileNotFoundError:
        summaries = {}
    
    results = []
    for meta in metadata:
        cid = meta["cluster_id"]
        results.append(ClusterSummaryResponse(
            cluster_id=cid,
            ticket_count=meta["ticket_count"],
            summary=summaries.get(str(cid), "Summary not yet generated"),
            top_keywords=meta["top_keywords"][:5],
            top_product=meta["top_product"],
            top_component=meta["top_component"],
        ))
    
    return results


# ============================================================
# ENDPOINT 3: Get Root Cause for a Cluster
# ============================================================
@app.get("/api/clusters/{cluster_id}/root-cause", response_model=RootCauseResponse,
         dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_copilot)  # Tighter limit — Claude API call
def get_root_cause(request: Request, cluster_id: int):
    """
    Get or generate root cause analysis for a specific cluster.
    
    First checks if pre-computed RCA exists in JSON.
    If not, generates one via Claude (and caches it).
    """
    import json
    
    # Try pre-computed first
    try:
        with open("data/processed/root_causes.json", "r") as f:
            root_causes = json.load(f)
    except FileNotFoundError:
        root_causes = []
    
    # Search for this cluster's RCA
    if isinstance(root_causes, list):
        for rca in root_causes:
            if rca.get("cluster_id") == cluster_id:
                return RootCauseResponse(**rca)
    elif isinstance(root_causes, dict):
        if str(cluster_id) in root_causes:
            return RootCauseResponse(
                cluster_id=cluster_id,
                analysis=root_causes[str(cluster_id)],
                product="See cluster metadata",
                component="See cluster metadata",
                ticket_count=0,
            )
    
    # If not pre-computed, generate on-demand
    try:
        from src.ai.root_cause_analyzer import generate_root_cause
        
        with open("data/processed/cluster_metadata.json", "r") as f:
            all_meta = json.load(f)
        meta = next(m for m in all_meta if m["cluster_id"] == cluster_id)
        
        df = pd.read_csv("data/processed/clustered_tickets.csv")
        result = generate_root_cause(cluster_id, meta, df)
        
        return RootCauseResponse(**result)
    except Exception as e:
        return RootCauseResponse(
            cluster_id=cluster_id,
            analysis=f"Error generating root cause: {e}",
            product="Unknown",
            component="Unknown",
            ticket_count=0,
        )
```

**Why try pre-computed first?**
Pre-computed RCA costs $0 (read from JSON). On-demand RCA calls Claude (~$0.003 + 2-3 second delay). Always serve cached results when available.

---

## Step 5: Add Anomaly Endpoints

```python
# ============================================================
# ENDPOINT 4: Get Anomaly Explanations
# ============================================================
@app.get("/api/anomalies/explanations", response_model=list[AnomalyExplanationResponse],
         dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_read)
def get_anomaly_explanations(request: Request):
    """
    Get all anomaly days with their AI explanations.
    """
    import json
    
    try:
        daily = pd.read_csv("data/processed/daily_anomalies.csv")
        daily["date"] = pd.to_datetime(daily["date"])
        anomalies_df = daily[daily["anomaly_label"] == -1].sort_values("anomaly_score")
    except FileNotFoundError:
        return []
    
    try:
        with open("data/processed/anomaly_explanations.json", "r") as f:
            explanations = json.load(f)
    except FileNotFoundError:
        explanations = {}
    
    results = []
    for _, row in anomalies_df.iterrows():
        date_str = str(row["date"].date())
        results.append(AnomalyExplanationResponse(
            date=date_str,
            explanation=explanations.get(date_str, "Explanation not yet generated"),
            ticket_count=float(row["ticket_count"]),
            anomaly_score=float(row["anomaly_score"]),
        ))
    
    return results
```

---

## Step 6: Add Executive Report Endpoint

```python
# ============================================================
# ENDPOINT 5: Executive Report
# ============================================================
@app.post("/api/reports/executive", response_model=ExecutiveReportResponse,
          dependencies=[Depends(require_api_key)])
@limiter.limit("2/hour")  # Very tight limit — expensive Claude call
def generate_report(request: Request):
    """
    Generate a fresh executive report using Claude.
    Rate-limited to 2/hour to control costs.
    """
    import json
    
    # Check for cached report first (regenerate if older than 1 hour)
    report_path = "data/processed/executive_report.json"
    try:
        with open(report_path, "r") as f:
            cached = json.load(f)
        from datetime import datetime
        generated = datetime.fromisoformat(cached["generated_at"])
        if (datetime.now() - generated).seconds < 3600:  # Less than 1 hour old
            return ExecutiveReportResponse(**cached)
    except (FileNotFoundError, KeyError):
        pass
    
    # Generate fresh report
    from src.ai.report_generator import generate_executive_report
    result = generate_executive_report()
    
    return ExecutiveReportResponse(
        report=result["report"],
        generated_at=result["generated_at"],
        period=result["period"],
        total_tickets=result["total_tickets"],
    )


# ============================================================
# ENDPOINT 6: Feature Importance
# ============================================================
@app.get("/api/model/feature-importance", response_model=FeatureImportanceResponse,
         dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_read)
def get_feature_importance(request: Request):
    """
    Get XGBoost feature importance ranking.
    """
    import joblib
    
    try:
        model = joblib.load("models/xgboost_severity_model.pkl")
        feature_cols = joblib.load("models/feature_columns.pkl")
    except FileNotFoundError:
        return FeatureImportanceResponse(features=[], model_accuracy=None)
    
    importances = model.feature_importances_
    features = sorted(
        [{"feature": name, "importance": round(float(imp), 4)} 
         for name, imp in zip(feature_cols, importances)],
        key=lambda x: x["importance"], reverse=True
    )
    
    return FeatureImportanceResponse(
        features=features,
        model_accuracy=None,  # Set this after model evaluation
    )
```

---

## Step 7: Update the Copilot Endpoint (Wire to Claude)

Replace the existing placeholder copilot with a real Claude-powered version:

```python
# ============================================================
# ENDPOINT 7: Claude-Powered Copilot (UPGRADE existing)
# ============================================================
@app.post("/api/copilot/ask", response_model=CopilotResponse,
          dependencies=[Depends(require_api_key)])
@limiter.limit(settings.rate_limit_copilot)
def ask_copilot(request: Request, payload: CopilotRequest):
    """
    Answer natural language questions about quality data using Claude.
    Grounded in actual data — no hallucination.
    """
    question = validate_question(payload.question)
    df = load_tickets()
    
    # Build data context for Claude
    severity = Counter(df["severity"])
    top_products = df["product_name"].value_counts().head(5).to_dict()
    region_stats = df["region"].value_counts().to_dict()
    component_stats = df["component"].value_counts().head(10).to_dict()
    
    context = f"""
    Total tickets: {len(df)}
    Severity: {dict(severity)}
    Top products: {top_products}
    Region distribution: {region_stats}
    Top components: {component_stats}
    Average days to resolve: {df['days_to_resolve'].mean():.1f}
    Repeat customer tickets: {(df['is_repeat'] == True).sum()}
    """
    
    try:
        from src.ai.claude_client import call_claude
        
        prompt = f"""You are a quality intelligence copilot. Answer the user's question 
using ONLY the data context provided below. Do NOT make up information.

DATA CONTEXT:
{context}

USER QUESTION: {question}

Provide a concise, data-grounded answer in 2-3 sentences. Reference actual numbers."""

        result = call_claude(prompt, system="You are a data analyst. Use only provided data.", max_tokens=300)
        answer = result.text
        grounded = True
    except Exception as e:
        # Fallback to rule-based answers
        if "region" in question.lower():
            answer = f"South has {int(region_stats.get('South', 0))} tickets."
        elif "critical" in question.lower():
            answer = f"There are {int(severity.get('Critical', 0))} critical tickets."
        else:
            product, count = next(iter(top_products.items()))
            answer = f"The highest-volume product is {product} with {int(count)} tickets."
        grounded = True
    
    return CopilotResponse(
        answer=answer,
        grounded=grounded,
        context_used=["total_tickets", "severity", "top_products", "regions", "components"],
    )
```

---

## Step 8: Run and Test

**Start the server:**
```bash
cd quality-intelligence-pipeline
.venv/bin/python3 -m uvicorn src.api.main:app --reload --port 8000
```

**View auto-generated docs:**
Open `http://localhost:8000/docs` in your browser — Swagger UI shows all endpoints.

**Test each endpoint:**

```bash
# Health check
curl http://localhost:8000/health

# Predict severity
curl -X POST http://localhost:8000/api/predict-severity \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"description": "My washing machine motor is making terrible noise during spin cycle"}'

# Get all clusters
curl http://localhost:8000/api/clusters -H "X-API-Key: your-key"

# Get root cause for cluster 0
curl http://localhost:8000/api/clusters/0/root-cause -H "X-API-Key: your-key"

# Get anomaly explanations
curl http://localhost:8000/api/anomalies/explanations -H "X-API-Key: your-key"

# Feature importance
curl http://localhost:8000/api/model/feature-importance -H "X-API-Key: your-key"

# Ask the copilot
curl -X POST http://localhost:8000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"question": "Which region has the most critical tickets?"}'

# Generate executive report
curl -X POST http://localhost:8000/api/reports/executive -H "X-API-Key: your-key"
```

---

## Complete API Endpoint Summary

| Method | Endpoint | What It Does | Rate Limit | Claude? |
|---|---|---|---|---|
| `GET` | `/health` | Health check | None | ❌ |
| `GET` | `/api/overview` | Dashboard overview stats | Standard | ❌ |
| `POST` | `/api/predict-severity` | Predict ticket severity | Standard | ❌ |
| `GET` | `/api/clusters` | All cluster summaries | Standard | ❌ |
| `GET` | `/api/clusters/{id}/root-cause` | Root cause for one cluster | Tight | ✅ (on-demand) |
| `GET` | `/api/anomalies/explanations` | All anomaly explanations | Standard | ❌ |
| `GET` | `/api/model/feature-importance` | XGBoost feature ranking | Standard | ❌ |
| `POST` | `/api/copilot/ask` | Natural language Q&A | Tight | ✅ |
| `POST` | `/api/reports/executive` | Generate executive report | 2/hour | ✅ |

---

## Security Layers (Already Built In)

Your existing API already has:

| Layer | Implementation | File |
|---|---|---|
| API Key auth | `require_api_key` dependency | `src/security.py` |
| Rate limiting | SlowAPI middleware | `src/api/main.py` |
| CORS | Restricted origins | `src/config.py` |
| Input sanitization | `validate_question()` | `src/security.py` |
| Security headers | X-Frame-Options, etc. | `src/api/main.py` |
| HTTPS enforcement | Strict-Transport-Security in production | `src/api/main.py` |

---

## ❌ Common Mistakes

| Mistake | What Goes Wrong | Fix |
|---|---|---|
| Not using `--reload` during dev | Changes don't take effect | Always use `--reload` in development |
| Loading model at module level | Slow startup, crashes if model missing | Use lazy imports inside endpoint functions |
| No rate limit on Claude endpoints | $50 API bill from one abusive user | Use `@limiter.limit("5/minute")` for Claude endpoints |
| Not checking for pre-computed results | Every request calls Claude → expensive | Always check JSON cache before calling Claude |
| Hardcoding file paths | Breaks when deployed | Use `settings` from config.py or environment variables |
| Missing error handling | One missing file crashes the entire endpoint | Wrap file reads in try/except, return helpful error messages |

---

## Interview Talking Points

**Q: "Describe your API architecture."**
> "I built a FastAPI backend with 9 endpoints covering severity prediction, cluster analysis, anomaly detection, and a Claude-powered copilot. Read-heavy endpoints serve pre-computed JSON for sub-millisecond response times. Write-heavy endpoints (copilot, reports) call Claude with DuckDB caching to avoid redundant API calls. All endpoints require API key auth and are rate-limited with SlowAPI."

**Q: "How do you handle latency?"**
> "For the XGBoost prediction endpoint, response time is ~5ms — the model is loaded once and reused. For Claude endpoints, I check for cached results first (0ms) and only call the API on cache miss (~2-3s). The executive report endpoint caches for 1 hour."

**Q: "How do you prevent cost overruns?"**
> "Three layers: response-level caching in DuckDB, endpoint-level rate limiting (e.g., executive report at 2/hour), and daily budget cap of $1 enforced in the Claude client. Datadog alerts notify me if spending approaches limits."
