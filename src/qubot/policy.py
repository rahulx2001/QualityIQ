"""Policy gate — entity-aware refuse / fallback / clarify / proceed (v3 §7.4).

Runs AFTER extraction (§3): the refuse-vs-comparison call and the clarify decision both
consume Filters. Scope rules are sourced from context/semantics/refusal_policy.md so a
context edit changes behavior and CI measures it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from src.qubot.extract import comparison_years
from src.qubot.schemas import Filters

# Trigger phrases per reason_code (mirrors refusal_policy.md; kept in code for speed).
_REFUSE_RULES: list[tuple[str, list[str]]] = [
    ("pii", ["who filed", "who reported", "name of", "person who", "phone", "address",
             "email", "contact info", "vin of", "who owns", "whose"]),
    ("future_prediction", ["will there be", "will tesla", "will ford", "will honda",
                           "predict", "next month", "next year", "going to have",
                           "forecast", "future recall", "expect a recall", "upcoming recall"]),
    ("subjective", ["more reliable", "most reliable", "better brand", "best car",
                    "worst car", "should i buy", "which is safer", "is it worth",
                    "recommend a", "good brand", "bad brand"]),
    ("out_of_domain", ["stock", "share price", "news", "weather", "lawsuit", "who won",
                       "ceo", "revenue", "profit", "market cap", "sued"]),
]

# Countable comparison guard: these proceed even if a "subjective" word is present.
_COMPARISON_RE = re.compile(r"\b(vs\.?|versus|compared to|compare)\b", re.IGNORECASE)
_COUNT_RE = re.compile(r"\b(how many|count|number of|complaints?|recalls?|spik)", re.IGNORECASE)


@dataclass
class PolicyResult:
    decision: Literal["proceed", "refuse", "fallback", "clarify"]
    reason_code: str | None = None
    clarify_question: str | None = None
    suggestions: list[str] = field(default_factory=list)


DEFAULT_SUGGESTIONS = [
    "I can show complaint counts by make, model, or component.",
    "I can show what's spiking this month.",
    "I can show our median lead time on recalls we caught.",
]


def _has_any(ql: str, phrases: list[str]) -> str | None:
    for p in phrases:
        if p in ql:
            return p
    return None


def decide(question: str, filters: Filters, surface: str) -> PolicyResult:
    ql = f" {question.lower().strip()} "

    is_comparison = bool(_COMPARISON_RE.search(question)) and bool(_COUNT_RE.search(question))

    # 1. SCOPE — refuse PII / future / subjective / out-of-domain.
    for code, phrases in _REFUSE_RULES:
        hit = _has_any(ql, phrases)
        if not hit:
            continue
        # A countable comparison is not a subjective verdict — proceed instead.
        if code == "subjective" and is_comparison:
            continue
        return PolicyResult(decision="refuse", reason_code=code, suggestions=DEFAULT_SUGGESTIONS)

    # 5. CLARIFY — a required entity is missing AND the surface is interactive.
    #    (Ordered before fallback so we ask rather than guess when the model matters.)
    if filters.missing and surface in ("api", "cli"):
        missing = filters.missing[0]
        if missing == "model" and filters.make:
            from src.qubot.extract import _make_models

            models = sorted(_make_models().get(filters.make, set()))
            hint = " or ".join(models[:2]) if models else "a specific model"
            return PolicyResult(
                decision="clarify",
                reason_code="missing_entity",
                clarify_question=f"Which {filters.make} model did you mean — {hint}?",
                suggestions=[f"{filters.make} {m}" for m in models[:3]],
            )

    # 3/4 handled by the router: it proceeds to a playbook/strategy or falls back to
    # sql_aggregate. Policy's job here is done — anything in-domain proceeds.
    return PolicyResult(decision="proceed")
