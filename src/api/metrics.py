"""Per-question metrics + one structured log line per answer (v3 §9.3).

Lightweight in-process counters (no external deps). record_answer() is called from
agent._emit for every answer on every surface.
"""
from __future__ import annotations

import json
import logging
from collections import defaultdict
from threading import Lock

from src.qubot.schemas import QubotAnswer

logger = logging.getLogger("qubot.metrics")

_lock = Lock()
_counters: dict[str, float] = defaultdict(float)
_recent: list[dict] = []
_MAX_RECENT = 200


def _incr(name: str, by: float = 1.0) -> None:
    _counters[name] += by


def record_answer(ans: QubotAnswer) -> None:
    p = ans.plan
    with _lock:
        _incr("qubot.count")
        _incr("qubot.latency_ms.sum", ans.latency_ms)
        _incr("qubot.cost_usd.sum", ans.cost_usd)
        _incr(f"qubot.route.{p.route_id or 'none'}")
        if ans.refused:
            _incr("qubot.refused")
        # over-refusal suspect: refused despite extraction fully resolving the entities.
        resolved = any([p.filters.make, p.filters.model, p.filters.component,
                        p.filters.odi_number, p.filters.recall_id])
        if ans.refused and resolved and ans.reason_code not in ("missing_entity",):
            _incr("qubot.over_refusal_suspect")
        # citation validity: 1 when a deep answer grounded (didn't refuse for citations)
        if p.route_kind in ("playbook", "strategy") and not ans.refused:
            _incr("qubot.citation_valid.count")
            if ans.reason_code != "citation_unverified":
                _incr("qubot.citation_valid.ok")
        if p.repair is not None:
            _incr("qubot.repaired")
            _incr("qubot.repair_invalid_ids", len(p.repair.invalid_ids))
        if ans.cache_hit:
            _incr("qubot.cache_hit")
        if p.route_kind == "fast":
            _incr("qubot.fast_path")

        _recent.append({"route": p.route_id, "kind": p.route_kind,
                        "refused": ans.refused, "reason": ans.reason_code,
                        "latency_ms": ans.latency_ms})
        if len(_recent) > _MAX_RECENT:
            del _recent[0]

    # One structured log line per question, carrying the serialized Plan (§9.3).
    logger.info("qubot_answer %s", json.dumps({
        "route_kind": p.route_kind, "route_id": p.route_id,
        "policy": p.policy_decision, "reason": p.reason_code,
        "triggers": p.matched_triggers, "llm_calls": p.llm_calls,
        "steps": [{"id": s.step_id, "retriever": s.retriever, "rows": s.row_count,
                   "on_empty": s.on_empty_action} for s in p.steps],
        "context_version": p.context_version[:12],
        "repaired": p.repair.model_dump() if p.repair else None,
        "cost_usd": ans.cost_usd, "latency_ms": ans.latency_ms,
        "data_as_of": str(ans.data_as_of),
    }, default=str))


def snapshot() -> dict:
    """Aggregated metrics for a /metrics endpoint or the digest."""
    with _lock:
        c = dict(_counters)
    n = c.get("qubot.count", 0) or 1
    cv_n = c.get("qubot.citation_valid.count", 0) or 1
    return {
        "count": c.get("qubot.count", 0),
        "avg_latency_ms": round(c.get("qubot.latency_ms.sum", 0) / n, 1),
        "total_cost_usd": round(c.get("qubot.cost_usd.sum", 0), 4),
        "refused": c.get("qubot.refused", 0),
        "over_refusal_suspect": c.get("qubot.over_refusal_suspect", 0),
        "citation_valid_rate": round(c.get("qubot.citation_valid.ok", 0) / cv_n, 3),
        "repaired": c.get("qubot.repaired", 0),
        "repair_invalid_ids": c.get("qubot.repair_invalid_ids", 0),
        "cache_hit": c.get("qubot.cache_hit", 0),
        "fast_path": c.get("qubot.fast_path", 0),
        "routes": {k.split("qubot.route.")[1]: v for k, v in c.items()
                   if k.startswith("qubot.route.")},
    }
