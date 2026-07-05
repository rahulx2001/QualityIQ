"""DBSCAN cluster grouper (v2.1).

Loaded automatically by the factory when `models/cluster_dbscan.joblib`
exists. The artifact contains:

  {
    "dbscan":          <sklearn.cluster.DBSCAN instance, fitted>,
    "embedder":        <sentence-transformers.SentenceTransformer>,
    "label_per_id":    { cluster_id: human_label, ... },   # optional
    "metadata":        { "trained_on": "...", "n_samples": ..., "eps": ..., "min_samples": ... }
  }

The agent calls `assign(text, meta)`. The implementation embeds the
text and asks DBSCAN for the cluster.

For batch assignment (used by the warehouse's `cluster_browser`),
call `assign_batch(texts, metas)`.

If artifact or sentence-transformers is missing, the factory falls
back to the rule-based grouper.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from src.ml_runtime.interfaces import ClusterAssignment, ClusterGrouper

logger = logging.getLogger(__name__)

DEFAULT_ARTIFACT = Path(os.getenv("CLUSTER_MODEL_PATH", "models/cluster_dbscan.joblib"))


class DBSCANClusterGrouper:
    name = "cluster.dbscan.v1"

    def __init__(self, artifact_path: Path = DEFAULT_ARTIFACT):
        self.artifact_path = Path(artifact_path)
        self._bundle: dict[str, Any] | None = None
        self._load()

    def _load(self) -> None:
        if not self.artifact_path.exists():
            raise FileNotFoundError(
                f"DBSCAN artifact not found at {self.artifact_path}."
            )
        try:
            import joblib  # type: ignore
        except ImportError as e:
            raise ImportError("joblib is required to load the DBSCAN artifact.") from e
        self._bundle = joblib.load(self.artifact_path)
        logger.info(
            "loaded DBSCAN cluster model from %s (eps=%s, min_samples=%s)",
            self.artifact_path,
            self._bundle.get("metadata", {}).get("eps", "?"),
            self._bundle.get("metadata", {}).get("min_samples", "?"),
        )

    def assign(
        self, ticket_text: str, ticket_meta: dict[str, Any]
    ) -> ClusterAssignment:
        return self.assign_batch([ticket_text], [ticket_meta])[0]

    def assign_batch(
        self, texts: list[str], metas: list[dict[str, Any]]
    ) -> list[ClusterAssignment]:
        assert self._bundle is not None
        if not texts:
            return []
        embedder = self._bundle.get("embedder")
        if embedder is None:
            raise RuntimeError("DBSCAN bundle missing `embedder`")
        embs = embedder.encode(texts, normalize_embeddings=True)
        # If the bundle has a fitted DBSCAN and the embeddings were
        # produced by the same embedder, dbscan.fit_predict would overfit.
        # The production path is: use the bundle's stored `train_labels`
        # to do nearest-centroid assignment.
        train_emb = self._bundle.get("train_embeddings")
        train_labels = self._bundle.get("train_labels")
        if train_emb is None or train_labels is None:
            raise RuntimeError(
                "DBSCAN bundle missing `train_embeddings` and `train_labels`."
            )
        import numpy as np  # type: ignore

        train_emb = np.asarray(train_emb)
        # For each new embedding, find the closest train embedding and
        # inherit its cluster label. (DBSCAN's fit_predict doesn't
        # generalize to unseen points without re-fit.)
        sims = embs @ train_emb.T  # cosine since normalized
        nearest = sims.argmax(axis=1)
        labels = [int(train_labels[i]) for i in nearest]
        label_per_id = self._bundle.get("label_per_id", {})
        confs = sims.max(axis=1)
        return [
            ClusterAssignment(
                cluster_id=lab,
                label=label_per_id.get(str(lab), f"cluster_{lab}"),
                confidence=float(c),
            )
            for lab, c in zip(labels, confs, strict=False)
        ]
