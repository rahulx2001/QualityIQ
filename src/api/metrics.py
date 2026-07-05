"""Per-question metrics + one structured log line per answer (v3 §9.3).

Lightweight in-process counters. Optional Sentry/Datadog hooks when env vars are set (GAP 62).
record_answer() is called from agent._emit for every answer on every surface.
"""
from __future__ import annotations

import json
import logging
import os
import time
import urllib.request
from collections import defaultdict
from threading import Lock

from src.qubot.schemas import QubotAnswer

logger = logging.getLogger("qubot.metrics")
_observability_ready = False
_dd_key = os.getenv("DD_API_KEY", "").strip()


def send_metric(name: str, value: float) -> None:
    """Fire one gauge at Datadog. Fail silently — monitoring must never break the product."""
    if not _dd_key:
        return
    try:
        payload = json.dumps({
            "series": [{
                "metric": name,
                "type": 3,
                "points": [{"timestamp": int(time.time()), "value": value}],
            }],
        }).encode()
        req = urllib.request.Request(
            "https://api.datadoghq.com/api/v2/series",
            data=payload,
            headers={"DD-API-KEY": _dd_key, "Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=2)  # noqa: S310
    except Exception:
        pass


def init_observability() -> None:
    """Best-effort external observability wiring (no hard dependency)."""
    global _observability_ready
    if _observability_ready:
        return
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if dsn:
        try:
            import sentry_sdk

            sentry_sdk.init(dsn=dsn, traces_sample_rate=float(os.getenv("SENTRY_TRACES_RATE", "0.1")))
            logger.info("sentry initialized")
        except Exception as exc:
            logger.warning("sentry init skipped: %s", exc)
    if _dd_key:
        logger.info("datadog HTTP metrics enabled")
    elif os.getenv("DD_AGENT_HOST", "").strip():
        logger.info("datadog agent host configured (metrics via structured logs)")
    _observability_ready = True

_lock = Lock()
_counters: dict[str, float] = defaultdict(float)
_recent: list[dict] = []
_MAX_RECENT = 200


def _incr(name: str, by: float = 1.0) -> None:
    _counters[name] += by


def record_answer(ans: QubotAnswer) -> None:
    init_observability()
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
        if p.llm_calls == 0 and not ans.refused and p.policy_decision in ("proceed", "fallback"):
            _incr("qubot.fast_path")

        _recent.append({"route": p.route_id, "kind": p.route_kind,
                        "refused": ans.refused, "reason": ans.reason_code,
                        "latency_ms": ans.latency_ms})
        if len(_recent) > _MAX_RECENT:
            del _recent[0]

    send_metric("qubot.latency_ms", ans.latency_ms)
    send_metric("qubot.cost_usd", ans.cost_usd)
    if ans.refused:
        send_metric("qubot.refused", 1)
    if ans.cache_hit:
        send_metric("qubot.cache_hit", 1)
    if p.llm_calls == 0 and not ans.refused and p.policy_decision in ("proceed", "fallback"):
        send_metric("qubot.fast_path", 1)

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
