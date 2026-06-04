"""Public API schemas.

These models intentionally omit customer_id, purchase_date, city, and raw ticket
description so the dashboard only receives aggregate, PII-safe data.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class SeverityDistribution(BaseModel):
    low: int
    medium: int
    critical: int


class OverviewResponse(BaseModel):
    total_tickets: int
    critical_tickets: int
    anomaly_pattern_hits: int
    repeat_customers: int
    avg_days_to_resolve: float
    severity_distribution: SeverityDistribution


class AnomalyResponse(BaseModel):
    component: str
    product: str
    region: str
    ticket_count: int
    critical_rate: float
    severity_breakdown: dict[str, int]


class CopilotRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class CopilotResponse(BaseModel):
    answer: str
    grounded: bool = True
    context_used: list[str]
