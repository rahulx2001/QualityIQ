"""Context layer (v3 §6) — versioned resources, per-route matrix, hard token cap.

The one MCP property worth keeping: context is a list of named, hashed resources, not one
concatenated blob. Every Plan/report/baseline stamps a `context_version` so "the eval passed
against WHICH context?" is always answerable.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel

CONTEXT_DIR = Path(__file__).resolve().parents[2] / "context"
MAX_PACK_TOKENS = 3_000  # hard cap (§6.3)

# route_id -> extra context files (schemas for touched tables are auto-included below).
CONTEXT_MATRIX: dict[str, list[str]] = {
    "sql_aggregate":        ["routing/entities.md", "routing/mandatory_filters.md",
                             "routing/example_questions.md", "semantics/metric_definitions.md"],
    "cluster_themes":       ["routing/entities.md", "routing/example_questions.md",
                             "semantics/domain_glossary.md", "semantics/caveats.md"],
    "spikes_in_window":     ["routing/entities.md", "semantics/metric_definitions.md",
                             "semantics/caveats.md"],
    "similar_complaints":   ["routing/entities.md", "semantics/domain_glossary.md"],

    "backtest_proof":       ["semantics/metric_definitions.md", "semantics/caveats.md"],
    "spike_scan":           ["routing/entities.md", "semantics/metric_definitions.md"],
    "spike_before_recall":  ["routing/entities.md", "semantics/domain_glossary.md",
                             "semantics/caveats.md", "routing/join_keys.md"],
    "lead_time_scoreboard": ["semantics/metric_definitions.md", "semantics/caveats.md"],
    "comparison":           ["routing/entities.md", "semantics/metric_definitions.md"],
    "__refusal__":          ["semantics/refusal_policy.md"],
}

# Schema files auto-included per route (the "touched tables").
ROUTE_TABLES: dict[str, list[str]] = {
    "sql_aggregate":        ["complaints"],
    "spikes_in_window":     ["weekly_anomalies", "complaints"],
    "similar_complaints":   ["complaints"],
    "cluster_themes":       ["clusters", "cluster_assignments", "complaints"],
    "backtest_proof":       ["backtest_results", "recalls"],
    "spike_scan":           ["weekly_anomalies", "complaints"],
    "spike_before_recall":  ["backtest_results", "weekly_anomalies", "clusters",
                             "complaints", "recalls"],
    "lead_time_scoreboard": ["backtest_results"],
    "comparison":           ["complaints"],
    "__refusal__":          [],
}

# Truncation order when over budget: glossary -> caveats -> examples. Schemas NEVER cut.
_TRUNCATION_ORDER = [
    "semantics/domain_glossary.md",
    "semantics/caveats.md",
    "routing/example_questions.md",
]


class ContextResource(BaseModel):
    name: str            # "routing/entities.md"
    content: str
    sha256: str


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read(rel: str) -> ContextResource:
    content = (CONTEXT_DIR / rel).read_text(encoding="utf-8")
    return ContextResource(name=rel, content=content, sha256=_sha(content))


def _estimate_tokens(text: str) -> int:
    return len(text) // 4  # ~4 chars/token, adequate for a hard cap


def files_for_route(route_id: str) -> list[str]:
    """The ordered list of context files a route loads (schemas first, then matrix)."""
    schemas = [f"schemas/{t}.md" for t in ROUTE_TABLES.get(route_id, [])]
    extras = CONTEXT_MATRIX.get(route_id, [])
    # de-dupe while preserving order
    seen, out = set(), []
    for name in schemas + extras:
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def context_version(resources: list[ContextResource]) -> str:
    """sha256 over the sorted resource hashes (§6.2)."""
    joined = "\n".join(sorted(r.sha256 for r in resources))
    return _sha(joined)


def load_pack(route_id: str) -> tuple[list[ContextResource], str]:
    """Return (resources, context_version), token-capped (§6.2, §6.3)."""
    resources = [_read(name) for name in files_for_route(route_id)]

    # Enforce the token cap. Truncate/drop non-schema resources in the fixed order.
    def total() -> int:
        return sum(_estimate_tokens(r.content) for r in resources)

    for droppable in _TRUNCATION_ORDER:
        if total() <= MAX_PACK_TOKENS:
            break
        for i, r in enumerate(resources):
            if r.name == droppable:
                # Trim to whatever budget remains for this resource; drop entirely if none.
                others = total() - _estimate_tokens(r.content)
                budget_chars = max(0, (MAX_PACK_TOKENS - others) * 4)
                trimmed = r.content[:budget_chars].rstrip()
                if trimmed:
                    resources[i] = ContextResource(
                        name=r.name, content=trimmed + "\n\n[...truncated for token cap...]",
                        sha256=_sha(trimmed))
                else:
                    resources.pop(i)
                break

    return resources, context_version(resources)


def resource_refs(resources: list[ContextResource]) -> list[str]:
    """"name@sha256[:8]" refs for the Plan (§4.2)."""
    return [f"{r.name}@{r.sha256[:8]}" for r in resources]


def render_pack(resources: list[ContextResource]) -> str:
    """Assemble the pack into a single prompt block for synthesis."""
    blocks = [f"### {r.name}\n{r.content}" for r in resources]
    return "\n\n".join(blocks)
