"""In-memory server-side plan store for one-step follow-ups (audit C2).

Clients must reference `plan_id` from a prior `/api/ask` response — never supply Plan
objects directly. Plans expire after TTL to limit memory and replay windows.
"""
from __future__ import annotations

import time
from threading import Lock

from src.qubot.followup import plan_id as compute_plan_id
from src.qubot.schemas import Plan, QubotAnswer

_MAX_ENTRIES = 2_000
_TTL_SECONDS = 3600

_store: dict[str, tuple[Plan, float]] = {}
_lock = Lock()


def register_answer(ans: QubotAnswer) -> str:
    """Store a copy of the plan; return the plan_id stamped on API responses."""
    pid = compute_plan_id(ans.plan)
    with _lock:
        _purge_locked()
        _store[pid] = (ans.plan.model_copy(deep=True), time.time())
        if len(_store) > _MAX_ENTRIES:
            oldest = min(_store, key=lambda k: _store[k][1])
            del _store[oldest]
    return pid


def get_plan(plan_id: str) -> Plan | None:
    with _lock:
        entry = _store.get(plan_id)
        if not entry:
            return None
        plan, ts = entry
        if time.time() - ts > _TTL_SECONDS:
            del _store[plan_id]
            return None
        return plan.model_copy(deep=True)


def _purge_locked() -> None:
    now = time.time()
    expired = [k for k, (_, ts) in _store.items() if now - ts > _TTL_SECONDS]
    for k in expired:
        del _store[k]


def clear() -> None:
    """Test helper."""
    with _lock:
        _store.clear()