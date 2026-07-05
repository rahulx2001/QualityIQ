"""Policy gate — entity-aware refuse / fallback / clarify / proceed (v3 §7.4).

Runs AFTER extraction (§3). Scope rules are loaded from context/semantics/refusal_policy.md
so a context edit changes behavior and CI can measure it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

from src.qubot.extract import comparison_years
from src.qubot.schemas import Filters

_REFUSAL_POLICY_PATH = (
    Path(__file__).resolve().parents[2] / "context" / "semantics" / "refusal_policy.md"
)

_COMPARISON_RE = re.compile(r"\b(vs\.?|versus|compared to|compare)\b", re.IGNORECASE)
_COUNT_RE = re.compile(
    r"\b(how many|count|number of|complaints?|recalls?|spiking|spike|surging|surge|anomal|"
    r"trending|median|lead time|backtest|theme|cluster|similar|components?|what is)\b",
    re.IGNORECASE,
)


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


def _parse_refusal_policy(text: str) -> list[tuple[str, list[str]]]:
    """Parse MUST-refuse sections from refusal_policy.md (Triggers: \"...\" lines)."""
    rules: list[tuple[str, list[str]]] = []
    for m in re.finditer(
        r"\*\*[^*]+\*\*\s*\(`([^`]+)`\).*?Triggers:\s*([^\n]+)",
        text,
        re.DOTALL | re.IGNORECASE,
    ):
        code = m.group(1).strip()
        phrases = re.findall(r'"([^"]+)"', m.group(2))
        if phrases:
            rules.append((code, [p.lower() for p in phrases]))
    return rules


@lru_cache(maxsize=1)
def load_refuse_rules() -> list[tuple[str, list[str]]]:
    """Load refusal triggers from context (§6.1). Cached until process restart."""
    if not _REFUSAL_POLICY_PATH.exists():
        raise FileNotFoundError(f"refusal policy missing: {_REFUSAL_POLICY_PATH}")
    return _parse_refusal_policy(_REFUSAL_POLICY_PATH.read_text(encoding="utf-8"))


def reload_refuse_rules() -> None:
    """Invalidate cached rules (tests / hot reload)."""
    load_refuse_rules.cache_clear()


def _has_any(ql: str, phrases: list[str]) -> str | None:
    for p in phrases:
        if p in ql:
            return p
    return None


def _data_unanswerable(ql: str, filters: Filters, question: str) -> bool:
    """§7.4 step 2 — refuse when no warehouse table can support the question."""
    if comparison_years(question):
        return False
    has_entity = any([
        filters.make, filters.model, filters.component,
        filters.recall_id, filters.odi_number,
    ])
    if has_entity:
        return False
    if _COUNT_RE.search(question):
        return False
    # Vague in-domain phrasing without entities still falls through to sql_aggregate fallback.
    vague_ok = re.search(
        r"\b(brakes?|airbags?|steering|complaints?|recalls?|doing|situation|picture|read on)\b",
        ql,
    )
    if vague_ok:
        return False
    return True


def decide(question: str, filters: Filters, surface: str) -> PolicyResult:
    ql = f" {question.lower().strip()} "

    is_comparison = bool(_COMPARISON_RE.search(question)) and bool(_COUNT_RE.search(question))

    # 1. SCOPE — refuse PII / future / subjective / out-of-domain (from context file).
    for code, phrases in load_refuse_rules():
        hit = _has_any(ql, phrases)
        if not hit:
            continue
        if code == "subjective" and is_comparison:
            continue
        return PolicyResult(decision="refuse", reason_code=code, suggestions=DEFAULT_SUGGESTIONS)

    # 2. DATA — no table path can answer this as asked.
    if _data_unanswerable(ql, filters, question):
        return PolicyResult(
            decision="refuse",
            reason_code="unsupported_query",
            suggestions=DEFAULT_SUGGESTIONS,
        )

    # 5. CLARIFY — required entity missing on interactive surfaces.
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

    return PolicyResult(decision="proceed")