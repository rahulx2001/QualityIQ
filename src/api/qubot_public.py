"""Public API shapes for Qubot — omit audit-only fields (executed SQL)."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from src.qubot.schemas import Citation, Plan, QubotAnswer


class EvidencePublic(BaseModel):
    retriever: str
    rows: list[dict] = Field(default_factory=list)
    citable_ids: list[str] = Field(default_factory=list)


class QubotAnswerPublic(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    evidence: list[EvidencePublic] = Field(default_factory=list)
    plan: Plan
    refused: bool = False
    reason_code: str | None = None
    suggestions: list[str] = Field(default_factory=list)
    cost_usd: float = 0.0
    latency_ms: int = 0
    cache_hit: bool = False
    data_as_of: date
    report_path: str | None = None
    plan_id: str | None = None


def to_public(ans: QubotAnswer, *, plan_id: str | None = None) -> QubotAnswerPublic:
    return QubotAnswerPublic(
        answer=ans.answer,
        citations=ans.citations,
        evidence=[
            EvidencePublic(
                retriever=e.retriever,
                rows=e.rows,
                citable_ids=e.citable_ids,
            )
            for e in ans.evidence
        ],
        plan=ans.plan,
        refused=ans.refused,
        reason_code=ans.reason_code,
        suggestions=ans.suggestions,
        cost_usd=ans.cost_usd,
        latency_ms=ans.latency_ms,
        cache_hit=ans.cache_hit,
        data_as_of=ans.data_as_of,
        report_path=ans.report_path,
        plan_id=plan_id,
    )