"""ML Runtime — the seam layer between agents and ML artifacts.

This package implements the architecture's `// ML-DEFERRABLE` seams as
**drop-in artifacts**:

  * The agent calls `get_severity_scorer().score(text, ...)`.
  * The factory returns a `RuleBasedSeverityScorer` today.
  * When the user trains an XGBoost model and saves it to
    `models/severity_xgb.joblib`, the factory returns the
    `XGBoostSeverityScorer` instead — no agent code changes.

This is the *only* correct way to merge the rule-based v2 with the
ML v2.1. The alternative — touching the agents every time a model
ships — is the path to spaghetti.

The public API is in `src/ml_runtime/__init__.py`. The Protocols live
here so both sides (the agent caller and the ML implementer) can see
the contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

# ── Shared dataclasses (kept stable across implementations) ──────────


@dataclass(frozen=True)
class SeverityScore:
    severity: str  # 'Low' | 'Medium' | 'Critical'
    score: float  # 0..1 raw score
    confidence: float  # 0..1
    signals: list[str] = field(default_factory=list)  # which rules fired

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "score": round(self.score, 2),
            "confidence": round(self.confidence, 2),
            "signals": self.signals,
        }


@dataclass(frozen=True)
class SymptomExtraction:
    symptoms: list[str] = field(default_factory=list)
    component_hint: str | None = None
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "symptoms": self.symptoms,
            "component_hint": self.component_hint,
            "confidence": round(self.confidence, 2),
        }


@dataclass(frozen=True)
class ClusterAssignment:
    cluster_id: int  # -1 == noise in DBSCAN
    label: str  # human-readable, e.g. "drum_bearing_friction"
    confidence: float  # 0..1


@dataclass(frozen=True)
class AnomalyScore:
    is_anomaly: bool
    score: float  # lower = more anomalous for IF
    reason: str  # "rule:count>3x" or "iforest:0.87"


# ── The 5 Protocols (the contracts) ───────────────────────────────────


@runtime_checkable
class SeverityScorer(Protocol):
    """Score ticket severity. v2 = rules, v2.1 = XGBoost."""

    name: str

    def score(
        self,
        text: str,
        *,
        word_count: int | None = None,
        repeat_count: int = 0,
        age_months: int | None = None,
    ) -> SeverityScore: ...


@runtime_checkable
class SymptomExtractor(Protocol):
    """Extract canonical symptoms from free text. v2 = rules, v2.1 = classifier."""

    name: str

    def extract(
        self, text: str, known_component: str | None = None
    ) -> SymptomExtraction: ...


@runtime_checkable
class ClusterGrouper(Protocol):
    """Group tickets into semantic clusters. v2 = groupby, v2.1 = DBSCAN."""

    name: str

    def assign(
        self, ticket_text: str, ticket_meta: dict[str, Any]
    ) -> ClusterAssignment: ...


@runtime_checkable
class AnomalyDetector(Protocol):
    """Detect emerging defect patterns. v2 = count rule, v2.1 = Isolation Forest."""

    name: str

    def score(
        self,
        recent_count: int,
        baseline_count: float,
        *,
        window_days: int = 30,
    ) -> AnomalyScore: ...


@runtime_checkable
class TextEmbedder(Protocol):
    """Embed text into a vector. v2 = hash, v2.1 = sentence-transformer."""

    name: str
    dim: int

    def embed(self, text: str) -> list[float]: ...
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
