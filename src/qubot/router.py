"""Router — specificity-scored playbook match -> strategy -> fallback (v3 §7.3).

score(playbook) = (# trigger keywords matched) + (# required_entities resolved)
Winner = highest score with a minimum of 2. Ties / all-below-minimum -> single strategy.
Every decision records matched_triggers in the Plan (explainability + eval-checkable).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.qubot.playbooks import load_playbooks
from src.qubot.schemas import Filters

MIN_SCORE = 2


@dataclass
class Route:
    kind: str            # "playbook" | "strategy" | "fast"
    route_id: str
    depth: str           # "fast" | "deep"
    matched_triggers: list[str] = field(default_factory=list)


# Strategy (single-retriever) trigger keywords, checked when no playbook wins.
_STRATEGY_TRIGGERS: dict[str, list[str]] = {
    "spikes_in_window":   ["spiking", "spike", "surge", "surging", "emerging", "trending",
                           "anomaly", "anomalies", "unusual"],
    "similar_complaints": ["similar", "similar to", "like this", "same as", "related",
                           "complaints like", "resemble"],
    "cluster_themes":     ["theme", "themes", "cluster", "pattern", "topics", "what are people"],
    "backtest_proof":     ["backtest", "caught", "lead time", "was the recall", "did we catch"],
}

_FAST_RECENCY = ["this month", "right now", "this week", "last 30 days", "past 30 days",
                 "currently", "at the moment", "lately", "recently"]
_WHY_WORDS = ["why", "how come", "explain", "reason", "root cause"]
_COUNT_WORDS = ["how many", "count", "number of", "total"]


def _entity_resolved(name: str, filters: Filters) -> bool:
    if name == "recall_id_or_model":
        return bool(filters.recall_id or filters.model)
    return bool(getattr(filters, name, None))


def _is_fast(question: str, filters: Filters) -> bool:
    """Fast path: recency word + single metric + no 'why' (§8.2)."""
    ql = question.lower()
    has_recency = any(w in ql for w in _FAST_RECENCY)
    has_why = any(w in ql for w in _WHY_WORDS)
    single_metric = any(w in ql for w in _COUNT_WORDS) or bool(filters.component)
    # A model implies its make, so count the vehicle as ONE entity, not two.
    vehicle = bool(filters.make or filters.model)
    n_entities = vehicle + bool(filters.component) + bool(filters.odi_number or filters.recall_id)
    return has_recency and single_metric and not has_why and n_entities <= 2


def route(question: str, filters: Filters) -> Route:
    ql = f" {question.lower()} "

    # 1. Playbooks — scored.
    best: Route | None = None
    best_score = -1
    for pb in load_playbooks().values():
        matched = [kw for kw in pb.trigger_keywords if kw.lower() in ql]
        ent_hits = sum(_entity_resolved(e, filters) for e in pb.required_entities)
        score = len(matched) + ent_hits
        if score > best_score and score >= MIN_SCORE and matched:
            best_score = score
            best = Route(kind="playbook", route_id=pb.id, depth=pb.depth,
                         matched_triggers=matched)
        elif score == best_score and best is not None:
            best = None  # tie -> fall through to strategy (undefined winner is a bug)

    if best is not None:
        return best

    # 2. Fast path (skip-LLM) — before deep strategy.
    if _is_fast(question, filters):
        return Route(kind="fast", route_id="sql_aggregate", depth="fast",
                     matched_triggers=[w for w in _FAST_RECENCY if w in ql])

    # 3. Single-strategy retriever by keyword.
    strat_best, strat_matched, strat_score = None, [], 0
    for rid, kws in _STRATEGY_TRIGGERS.items():
        m = [kw for kw in kws if kw in ql]
        if len(m) > strat_score:
            strat_best, strat_matched, strat_score = rid, m, len(m)
    if strat_best:
        return Route(kind="strategy", route_id=strat_best, depth="deep",
                     matched_triggers=strat_matched)

    # 4. Fallback — in-domain + countable but unrouted -> sql_aggregate.
    return Route(kind="strategy", route_id="sql_aggregate", depth="deep", matched_triggers=[])
