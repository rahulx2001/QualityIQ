"""Core schemas — BUILD ITEM #1 (v3 §4). Every other module conforms to these.

QubotAnswer is the product; Plan is the audit artifact embedded in every answer.
"""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

# ─────────────────────────── extraction output ────────────────────────────


class Filters(BaseModel):
    """Deterministically extracted entities (§4.1). No LLM ever fills these."""

    component: str | None = None      # gazetteer-normalized (brakes -> SERVICE BRAKES)
    make: str | None = None
    model: str | None = None
    model_year: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    odi_number: str | None = None
    recall_id: str | None = None
    missing: list[str] = Field(default_factory=list)  # implied but unresolved entities


# ─────────────────────────── the audit artifact ───────────────────────────


class StepRecord(BaseModel):
    step_id: str
    retriever: str
    params: dict = Field(default_factory=dict)   # post-validation, as executed
    row_count: int = 0
    elapsed_ms: int = 0
    on_empty_action: Literal["none", "aborted", "skipped"] = "none"


class RepairRecord(BaseModel):
    invalid_ids: list[str] = Field(default_factory=list)     # what Claude invented
    invalid_numbers: list[str] = Field(default_factory=list)  # narrated counts not in evidence
    source_retrievers: list[str] = Field(default_factory=list)  # which evidence sets
    succeeded: bool = False                                   # passed re-verification?


class Plan(BaseModel):
    question_norm: str
    surface: Literal["api", "cli", "digest"]
    policy_decision: Literal["proceed", "refuse", "fallback", "clarify"]
    reason_code: str | None = None
    filters: Filters
    route_kind: Literal["playbook", "strategy", "fast", "comparison"] = "strategy"
    route_id: str = ""
    matched_triggers: list[str] = Field(default_factory=list)
    depth: Literal["fast", "deep"] = "deep"
    steps: list[StepRecord] = Field(default_factory=list)
    context_resources: list[str] = Field(default_factory=list)  # "name@sha256[:8]"
    context_version: str = ""
    llm_calls: int = 0
    repair: RepairRecord | None = None
    parent_plan_id: str | None = None
    followup_changes: list[str] = Field(default_factory=list)


# ─────────────────────────── retriever output ─────────────────────────────


class Evidence(BaseModel):
    """Stable shape — the ONLY thing playbooks may `bind:` from (§4.3)."""

    retriever: str
    rows: list[dict] = Field(default_factory=list)   # column -> value
    citable_ids: list[str] = Field(default_factory=list)  # ODI / campaign numbers in rows
    sql: str = ""                                    # exact statement executed (audit)


# ─────────────────────────────── the product ──────────────────────────────


class Citation(BaseModel):
    id: str
    kind: Literal["odi", "recall"]


class QubotAnswer(BaseModel):
    answer: str                                      # prose (deep) or rendering (fast)
    citations: list[Citation] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    plan: Plan
    refused: bool = False
    reason_code: str | None = None
    suggestions: list[str] = Field(default_factory=list)
    cost_usd: float = 0.0
    latency_ms: int = 0
    cache_hit: bool = False
    data_as_of: date                                 # stamped on EVERY answer (§8.3)
    report_path: str | None = None
