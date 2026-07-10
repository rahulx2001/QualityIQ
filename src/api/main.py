"""Secure FastAPI backend for the RootSkew platform.

Existing routes preserved (overview, anomalies).
New agent surface (architecture Task 4) added: support, rca, quality,
plus the Action Ledger read endpoints. The toy keyword copilot was removed
in v3 — grounded Q&A now lives at POST /api/ask (see ask_routes below).
"""

from __future__ import annotations

import os
from pathlib import Path

# Load .env before Settings initializes (local uvicorn without exported APP_ENV).
def _bootstrap_env() -> None:
    if os.getenv("QUBOT_TESTING"):
        return
    try:
        from dotenv import load_dotenv

        root = Path(__file__).resolve().parents[2]
        load_dotenv(root / ".env")
        # Local dev only — never apply predictable auth in production/Docker.
        if not os.getenv("APP_ENV"):
            os.environ.setdefault("APP_ENV", "development")
        if os.getenv("APP_ENV", "").strip().lower() == "development":
            os.environ.setdefault("DASHBOARD_API_KEY", "devkey")
    except ImportError:
        pass


_bootstrap_env()

import logging
import time
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from src.api.routes import agents as agents_routes
from src.api.routes import clusters as clusters_routes
from src.api.routes import ledger as ledger_routes
from src.api.routes import ml_runtime as ml_runtime_routes
from src.api.routes import quality as quality_routes
from src.api.schemas import (
    AnomalyResponse,
    OverviewResponse,
    SeverityDistribution,
)
from src.config import settings
from src.data.warehouse import get_warehouse
from src.ledger import ensure_schema as ensure_ledger_schema
from src.security import require_api_key

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    try:
        get_warehouse()
        logger.info("warehouse initialized")
    except Exception as e:  # noqa: BLE001
        logger.warning("warehouse init failed: %s", e)
    try:
        ensure_ledger_schema()
        logger.info("action_ledger schema ready")
    except Exception as e:  # noqa: BLE001
        logger.warning("ledger init failed: %s", e)
    yield


app = FastAPI(
    title="RootSkew API",
    version="2.0.0",
    docs_url=None if settings.is_production else "/docs",
    lifespan=_lifespan,
)
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    lambda request, exc: JSONResponse(
        {"detail": "Rate limit exceeded"}, status_code=429
    ),
)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)


@app.middleware("http")
async def track_api_latency(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        from src.api.metrics import send_metric

        send_metric("api.request.latency_ms", (time.perf_counter() - start) * 1000)
    return response


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    return response


# ── Legacy routes (preserved) ──────────────────────────────────────────


def load_tickets() -> pd.DataFrame:
    path = Path("data/raw/tickets.csv")
    if not path.is_file():
        raise FileNotFoundError(f"missing legacy tickets file: {path}")
    return pd.read_csv(path)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/api/overview",
    response_model=OverviewResponse,
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit_read)
def overview(request: Request) -> OverviewResponse:
    try:
        df = load_tickets()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    severity = Counter(df["severity"])
    return OverviewResponse(
        total_tickets=len(df),
        critical_tickets=int(severity.get("Critical", 0)),
        anomaly_pattern_hits=int((df["is_anomaly_pattern"] == True).sum()),  # noqa: E712
        repeat_customers=int((df["is_repeat"] == True).sum()),  # noqa: E712
        avg_days_to_resolve=round(float(df["days_to_resolve"].mean()), 2),
        severity_distribution=SeverityDistribution(
            low=int(severity.get("Low", 0)),
            medium=int(severity.get("Medium", 0)),
            critical=int(severity.get("Critical", 0)),
        ),
    )


@app.get(
    "/api/anomalies",
    response_model=list[AnomalyResponse],
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit_read)
def anomalies(request: Request) -> list[AnomalyResponse]:
    try:
        df = load_tickets()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    grouped = (
        df.groupby(["product_name", "component", "region"])
        .agg(
            ticket_count=("ticket_id", "count"),
            critical_count=("severity", lambda s: int((s == "Critical").sum())),
        )
        .reset_index()
    )
    grouped["critical_rate"] = (
        grouped["critical_count"] / grouped["ticket_count"] * 100
    ).round(1)
    top = grouped.sort_values(["critical_rate", "ticket_count"], ascending=False).head(
        10
    )
    alerts: list[AnomalyResponse] = []
    for row in top.to_dict("records"):
        scoped = df[
            (df["product_name"] == row["product_name"])
            & (df["component"] == row["component"])
            & (df["region"] == row["region"])
        ]
        alerts.append(
            AnomalyResponse(
                product=row["product_name"],
                component=row["component"],
                region=row["region"],
                ticket_count=int(row["ticket_count"]),
                critical_rate=float(row["critical_rate"]),
                severity_breakdown={
                    k: int(v) for k, v in Counter(scoped["severity"]).items()
                },
            )
        )
    return alerts


# ── New v2 agent + ledger + cluster + quality routes ───────────────────

app.include_router(agents_routes.router)
app.include_router(clusters_routes.router)
app.include_router(quality_routes.router)
app.include_router(ledger_routes.router)
app.include_router(ml_runtime_routes.router)

# TASK 5 — Knowledge Graph
from src.api.routes import knowledge as knowledge_routes  # noqa: E402

app.include_router(knowledge_routes.router)

# Qubot v3 — POST /api/ask (grounded analytics workflow). This is the single ask surface;
# the toy keyword copilot it replaced has been deleted. Inherits require_api_key + the
# slowapi limiter (settings.rate_limit_copilot is reused as the ask-endpoint limit).
from src.api.routes import ask as ask_routes  # noqa: E402
from src.api.routes import qubot_metrics as qubot_metrics_routes  # noqa: E402

app.include_router(ask_routes.router)
app.include_router(qubot_metrics_routes.router)

from src.api.routes import integrations as integrations_routes  # noqa: E402

app.include_router(integrations_routes.router)
