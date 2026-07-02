"""ML Runtime — public API.

Usage in the agents:

    from src.ml_runtime import (
        get_severity_scorer,
        get_symptom_extractor,
        get_cluster_grouper,
        get_anomaly_detector,
        get_text_embedder,
        active_models,
    )

    sev = get_severity_scorer().score(text, ...)
    sym = get_symptom_extractor().extract(text)
    grp = get_cluster_grouper().assign(text, meta)
    ano = get_anomaly_detector().score(recent, baseline)
    vec = get_text_embedder().embed(text)

The factory (registry.py) inspects the `models/` directory at startup
and returns the ML implementation if an artifact is present, otherwise
the rule-based fallback. The agents never reference an implementation
directly.
"""

from src.ml_runtime.interfaces import (
    AnomalyDetector,
    AnomalyScore,
    ClusterAssignment,
    ClusterGrouper,
    SeverityScore,
    SeverityScorer,
    SymptomExtraction,
    SymptomExtractor,
    TextEmbedder,
)
from src.ml_runtime.registry import (
    active_models,
    get_anomaly_detector,
    get_cluster_grouper,
    get_severity_scorer,
    get_symptom_extractor,
    get_text_embedder,
)

__all__ = [
    "AnomalyDetector",
    "AnomalyScore",
    "ClusterAssignment",
    "ClusterGrouper",
    "SeverityScore",
    "SeverityScorer",
    "SymptomExtraction",
    "SymptomExtractor",
    "TextEmbedder",
    "active_models",
    "get_anomaly_detector",
    "get_cluster_grouper",
    "get_severity_scorer",
    "get_symptom_extractor",
    "get_text_embedder",
]
