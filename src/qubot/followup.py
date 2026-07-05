"""One-step follow-up refinement (v3 parity, minimal).

Supports deterministic filter/param tweaks from a prior Plan — not multi-turn memory.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

from src.qubot.extract import data_as_of, gazetteers, resolve_dates
from src.qubot.retrievers import ALLOWED_GROUP_BY
from src.qubot.schemas import Filters, Plan

_YEAR_RE = re.compile(r"\b(19[9]\d|20[0-2]\d)\b")
_REFINE_MARKERS = re.compile(
    r"\b(now|only|just|filter|same|break|group|limit|last\s+\d+|past\s+\d+|"
    r"for\s+the|show\s+the\s+same|make\s+it|instead|narrow|restrict)\b",
    re.IGNORECASE,
)
_NEW_QUESTION = re.compile(
    r"\b(what|why|how many|how much|tell me|explain|compare|versus|vs\.?|"
    r"predict|will there|who filed|should i)\b",
    re.IGNORECASE,
)


@dataclass
class FollowupPatch:
    filters: Filters
    param_overrides: dict = field(default_factory=dict)
    changes: list[str] = field(default_factory=list)


@dataclass
class FollowupResult:
    kind: Literal["apply", "clarify", "unrelated", "refuse"]
    message: str = ""
    patch: FollowupPatch | None = None
    suggestions: list[str] = field(default_factory=list)


def plan_id(plan: Plan) -> str:
    raw = f"{plan.question_norm}|{plan.route_id}|{plan.context_version}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _match_entity(text: str, canonical: list[str], synonyms: dict[str, str]) -> str | None:
    ql = f" {text.lower()} "
    for syn, canon in sorted(synonyms.items(), key=lambda kv: -len(kv[0])):
        if f" {syn} " in ql:
            return canon if canon in canonical else None
    for item in sorted(canonical, key=len, reverse=True):
        if f" {item.lower()} " in ql:
            return item
    return None


def _parse_days(text: str) -> int | None:
    m = re.search(r"\b(?:last|past)\s+(\d+)\s+days?\b", text, re.IGNORECASE)
    return int(m.group(1)) if m else None


def _parse_group_by(text: str) -> list[str] | None:
    ql = text.lower()
    if not re.search(r"\b(break|group|split|by)\b", ql):
        return None
    cols = [c for c in ALLOWED_GROUP_BY if re.search(rf"\bby\s+{c}\b|\b{re.escape(c)}\b", ql)]
    if cols:
        return cols[:3]
    if "component" in ql:
        return ["component"]
    if "model" in ql:
        return ["model"]
    if "make" in ql:
        return ["make"]
    return None


def _parse_limit(text: str) -> int | None:
    m = re.search(r"\b(?:top|limit|first)\s+(\d+)\b", text, re.IGNORECASE)
    if m:
        return min(int(m.group(1)), 50)
    m = re.search(r"\bshow\s+(\d+)\b", text, re.IGNORECASE)
    return min(int(m.group(1)), 50) if m else None


def parse_followup(followup: str, prior: Plan) -> FollowupResult:
    text = (followup or "").strip()
    if not text:
        return FollowupResult(
            kind="clarify",
            message="What would you like to change — date range, make, model, component, or grouping?",
            suggestions=["now filter to 2024", "only Honda", "break it down by component"],
        )

    if _NEW_QUESTION.search(text) and not _REFINE_MARKERS.search(text):
        return FollowupResult(
            kind="unrelated",
            message="That looks like a new question. Submit it separately instead of as a follow-up.",
            suggestions=[prior.question_norm],
        )

    g = gazetteers()
    merged = prior.filters.model_copy(deep=True)
    overrides: dict = {}
    changes: list[str] = []
    ambiguous: list[str] = []

    days = _parse_days(text)
    if days:
        as_of = data_as_of()
        merged.date_from = as_of - timedelta(days=days)
        merged.date_to = as_of
        changes.append(f"date_range=last_{days}_days")

    if re.search(r"\bfilter\s+to\b|\bin\s+20\d{2}\b|\bfor\s+20\d{2}\b", text, re.IGNORECASE):
        years = [int(y) for y in _YEAR_RE.findall(text)]
        if len(years) == 1:
            y = years[0]
            merged.date_from = date(y, 1, 1)
            merged.date_to = date(y, 12, 31)
            changes.append(f"year={y}")
        elif len(years) > 1:
            ambiguous.append("multiple years in follow-up")

    d_from, d_to = resolve_dates(text, data_as_of())
    if d_from and d_to and not days:
        merged.date_from, merged.date_to = d_from, d_to
        changes.append(f"date_range={d_from}_to_{d_to}")

    make = _match_entity(text, g["makes"], g["make_syn"])
    if make:
        merged.make = make
        changes.append(f"make={make}")

    model = _match_entity(text, g["models"], g["model_syn"])
    if model:
        merged.model = model
        changes.append(f"model={model}")

    component = _match_entity(text, g["components"], g["component_syn"])
    if component:
        merged.component = component
        changes.append(f"component={component}")

    group_by = _parse_group_by(text)
    if group_by:
        overrides["group_by"] = group_by
        changes.append(f"group_by={','.join(group_by)}")

    limit = _parse_limit(text)
    if limit:
        overrides["limit"] = limit
        changes.append(f"limit={limit}")

    if ambiguous:
        return FollowupResult(
            kind="clarify",
            message=f"Ambiguous follow-up ({'; '.join(ambiguous)}). Please be more specific.",
            suggestions=["now filter to 2024", "only Honda Civic", "break it down by model"],
        )

    if not changes:
        if _REFINE_MARKERS.search(text):
            return FollowupResult(
                kind="clarify",
                message=(
                    "I can refine date range, make, model, component, grouping, or limit. "
                    "What should change?"
                ),
                suggestions=["now filter to 2024", "only Honda", "break it down by component"],
            )
        return FollowupResult(
            kind="unrelated",
            message="That follow-up doesn't map to a safe filter change. Ask a new question instead.",
            suggestions=[prior.question_norm],
        )

    return FollowupResult(
        kind="apply",
        patch=FollowupPatch(filters=merged, param_overrides=overrides, changes=changes),
    )