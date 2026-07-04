"""Secure FastAPI backend for the QualityIQ / Foreman platform.

Existing routes preserved (overview, anomalies, copilot).
New agent surface (architecture Task 4) added: support, rca, quality,
plus the Action Ledger read endpoints.
"""

from __future__ import annotations

import logging
from collections import Counter

import pandas as pd
from fastapi import Depends, FastAPI, Request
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
    CopilotRequest,
    CopilotResponse,
    OverviewResponse,
    SeverityDistribution,
)
from src.config import settings
from src.data.warehouse import get_warehouse
from src.ledger import ensure_schema as ensure_ledger_schema
from src.security import require_api_key, validate_question

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Foreman API",
    version="2.0.0",
    docs_url=None if settings.is_production else "/docs",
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


# ── Startup: warm the data warehouse and the ledger ────────────────────


@app.on_event("startup")
def _startup() -> None:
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


# ── Legacy routes (preserved) ──────────────────────────────────────────


def load_tickets() -> pd.DataFrame:
    return pd.read_csv("data/raw/tickets.csv")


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
    df = load_tickets()
    severity = Counter(df["severity"])
    return OverviewResponse(
        total_tickets=len(df),
        critical_tickets=int(severity["Critical"]),
        anomaly_pattern_hits=int((df["is_anomaly_pattern"] == True).sum()),  # noqa: E712
        repeat_customers=int((df["is_repeat"] == True).sum()),  # noqa: E712
        avg_days_to_resolve=round(float(df["days_to_resolve"].mean()), 2),
        severity_distribution=SeverityDistribution(
            low=int(severity["Low"]),
            medium=int(severity["Medium"]),
            critical=int(severity["Critical"]),
        ),
    )


@app.get(
    "/api/anomalies",
    response_model=list[AnomalyResponse],
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit_read)
def anomalies(request: Request) -> list[AnomalyResponse]:
    df = load_tickets()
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


@app.post(
    "/api/copilot/ask",
    response_model=CopilotResponse,
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit_copilot)
def ask_copilot(request: Request, payload: CopilotRequest) -> CopilotResponse:
    question = validate_question(payload.question)
    df = load_tickets()
    severity = Counter(df["severity"])
    top_products = df["product_name"].value_counts().head(3).to_dict()
    region_stats = df["region"].value_counts().to_dict()

    if "region" in question.lower() or "south" in question.lower():
        answer = (
            f"South has {int(region_stats.get('South', 0))} tickets. "
            f"East is close with {int(region_stats.get('East', 0))} tickets."
        )
    elif "critical" in question.lower():
        answer = (
            f"There are {int(severity.get('Critical', 0))} critical tickets "
            f"out of {len(df)} total tickets."
        )
    else:
        product, count = next(iter(top_products.items()))
        answer = (
            f"The highest-volume product is {product} with {int(count)} tickets. "
            "Use the RCA view to inspect component and region patterns."
        )

    return CopilotResponse(
        answer=answer,
        context_used=[
            "total_tickets",
            "top_products",
            "severity_distribution",
            "region_breakdown",
        ],
    )


# ── New v2 agent + ledger + cluster + quality routes ───────────────────

app.include_router(agents_routes.router)
app.include_router(clusters_routes.router)
app.include_router(quality_routes.router)
app.include_router(ledger_routes.router)
app.include_router(ml_runtime_routes.router)

# TASK 5 — Knowledge Graph
from src.api.routes import knowledge as knowledge_routes  # noqa: E402

app.include_router(knowledge_routes.router)

# Qubot v3 — POST /api/ask (grounded analytics workflow; replaces the toy copilot above).
# Inherits require_api_key + the slowapi limiter already used by /api/copilot/ask.
from src.api.routes import ask as ask_routes  # noqa: E402

app.include_router(ask_routes.router)
