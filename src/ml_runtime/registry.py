"""ML Runtime — registry (the auto-discovery layer).

Every `get_*()` function checks whether a model artifact is on disk
and returns the ML implementation if so; otherwise the rule-based
fallback. This is the *only* place that decides what runs at inference
time. The agents always import from this module — they never
reference an implementation directly.

To plug in your ML:

    1. Train the model in your notebook.
    2. Save the artifact to the path the factory checks (see below).
    3. Restart the API. The factory picks up the new model
       automatically; no code change, no agent change.

Paths (override with env vars):

    Severity  : models/severity_xgb.joblib         (SEVERITY_MODEL_PATH)
    Symptoms  : models/symptom_classifier/         (SYMPTOM_MODEL_DIR)
    Clusters  : models/cluster_dbscan.joblib       (CLUSTER_MODEL_PATH)
    Anomaly   : models/anomaly_iforest.joblib      (ANOMALY_MODEL_PATH)
    Embeddings: models/embeddings/                 (EMBEDDING_MODEL_DIR)
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path

from src.ml_runtime.interfaces import (
    AnomalyDetector,
    ClusterGrouper,
    SeverityScorer,
    SymptomExtractor,
    TextEmbedder,
)

logger = logging.getLogger(__name__)

# ── Default artifact paths (overridable via env) ─────────────────────

PATHS = {
    "severity": Path(os.getenv("SEVERITY_MODEL_PATH", "models/severity_xgb.joblib")),
    "symptoms": Path(os.getenv("SYMPTOM_MODEL_DIR", "models/symptom_classifier")),
    "clusters": Path(os.getenv("CLUSTER_MODEL_PATH", "models/cluster_dbscan.joblib")),
    "anomaly": Path(os.getenv("ANOMALY_MODEL_PATH", "models/anomaly_iforest.joblib")),
    "embeddings": Path(os.getenv("EMBEDDING_MODEL_DIR", "models/embeddings")),
}


def _try_load(impl_cls, artifact_path: Path, fallback_cls, kind: str):
    """Try the ML impl; on any error, return the rule-based fallback.

    The error is logged once at INFO level so the operator can see
    which artifact is missing or malformed. The fallback is silent.
    """
    try:
        if not artifact_path.exists():
            raise FileNotFoundError(f"no artifact at {artifact_path}")
        instance = impl_cls(artifact_path)
        logger.info(
            "ML runtime: using %s (%s from %s)",
            kind,
            instance.name,
            artifact_path,
        )
        return instance
    except Exception as e:  # noqa: BLE001
        logger.info(
            "ML runtime: falling back to rules for %s (%s: %s)",
            kind,
            type(e).__name__,
            e,
        )
        return fallback_cls()


@lru_cache(maxsize=1)
def get_severity_scorer() -> SeverityScorer:
    from src.ml_runtime.severity.rule_based import RuleBasedSeverityScorer
    from src.ml_runtime.severity.xgboost import XGBoostSeverityScorer

    return _try_load(
        XGBoostSeverityScorer, PATHS["severity"], RuleBasedSeverityScorer, "severity"
    )


@lru_cache(maxsize=1)
def get_symptom_extractor() -> SymptomExtractor:
    from src.ml_runtime.symptoms.rule_based import RuleBasedSymptomExtractor
    from src.ml_runtime.symptoms.transformer_classifier import (
        TransformerSymptomExtractor,
    )

    return _try_load(
        TransformerSymptomExtractor,
        PATHS["symptoms"],
        RuleBasedSymptomExtractor,
        "symptoms",
    )


@lru_cache(maxsize=1)
def get_cluster_grouper() -> ClusterGrouper:
    from src.ml_runtime.clustering.dbscan import DBSCANClusterGrouper
    from src.ml_runtime.clustering.rule_based import RuleBasedClusterGrouper

    return _try_load(
        DBSCANClusterGrouper, PATHS["clusters"], RuleBasedClusterGrouper, "clusters"
    )


@lru_cache(maxsize=1)
def get_anomaly_detector() -> AnomalyDetector:
    from src.ml_runtime.anomaly.isolation_forest import IsolationForestAnomalyDetector
    from src.ml_runtime.anomaly.rule_based import RuleBasedAnomalyDetector

    return _try_load(
        IsolationForestAnomalyDetector,
        PATHS["anomaly"],
        RuleBasedAnomalyDetector,
        "anomaly",
    )


@lru_cache(maxsize=1)
def get_text_embedder() -> TextEmbedder:
    from src.ml_runtime.embeddings.hash_embedder import HashTextEmbedder
    from src.ml_runtime.embeddings.sentence_transformer import (
        SentenceTransformerTextEmbedder,
    )

    return _try_load(
        SentenceTransformerTextEmbedder,
        PATHS["embeddings"],
        HashTextEmbedder,
        "embeddings",
    )


def active_models() -> dict[str, str]:
    """Return {kind: impl_name} for the dashboard's "what's running" view."""
    return {
        "severity": get_severity_scorer().name,
        "symptoms": get_symptom_extractor().name,
        "clusters": get_cluster_grouper().name,
        "anomaly": get_anomaly_detector().name,
        "embeddings": get_text_embedder().name,
    }
