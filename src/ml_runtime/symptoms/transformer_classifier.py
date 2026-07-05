"""Transformer-based symptom classifier (v2.1).

Loaded automatically by the factory when `models/symptom_classifier/`
exists. The directory is expected to contain:

  - Sentence-transformer model files (config.json, pytorch_model.bin, ...)
  - `head.joblib`  (the sklearn/lightgbm head on top of the embeddings)
  - `labels.json`  (the canonical symptom label list, in order)

Inference:
  1. Embed the text with sentence-transformer (384 dims, all-MiniLM-L6-v2).
  2. Run the head.
  3. Return SymptomExtraction.

If the directory or sentence-transformers is missing, the factory
falls back to the rule-based extractor.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from src.ml_runtime.interfaces import SymptomExtraction, SymptomExtractor

logger = logging.getLogger(__name__)

DEFAULT_ARTIFACT_DIR = Path(os.getenv("SYMPTOM_MODEL_DIR", "models/symptom_classifier"))


class TransformerSymptomExtractor:
    name = "symptoms.transformer.v1"

    def __init__(self, artifact_dir: Path = DEFAULT_ARTIFACT_DIR):
        self.artifact_dir = Path(artifact_dir)
        self._encoder: Any = None
        self._head: Any = None
        self._labels: list[str] = []
        self._component_map: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not self.artifact_dir.exists():
            raise FileNotFoundError(
                f"Symptom-classifier artifact not found at {self.artifact_dir}."
            )
        try:
            import joblib  # type: ignore
            from sentence_transformers import SentenceTransformer  # type: ignore
        except ImportError as e:
            raise ImportError(
                "sentence-transformers + joblib are required to load the "
                "symptom classifier. Add them to requirements.txt."
            ) from e
        self._encoder = SentenceTransformer(str(self.artifact_dir))
        head_path = self.artifact_dir / "head.joblib"
        labels_path = self.artifact_dir / "labels.json"
        component_map_path = self.artifact_dir / "component_map.json"
        if not (head_path.exists() and labels_path.exists()):
            raise FileNotFoundError(
                f"Missing head.joblib or labels.json in {self.artifact_dir}"
            )
        self._head = joblib.load(head_path)
        self._labels = json.loads(labels_path.read_text())
        if component_map_path.exists():
            self._component_map = json.loads(component_map_path.read_text())
        logger.info(
            "loaded symptom classifier from %s (%d labels)",
            self.artifact_dir,
            len(self._labels),
        )

    def extract(
        self, text: str, known_component: str | None = None
    ) -> SymptomExtraction:
        if not text:
            return SymptomExtraction()
        emb = self._encoder.encode([text], normalize_embeddings=True)
        proba = self._head.predict_proba(emb)[0]
        # Threshold-based multi-label: pick labels with proba > 0.3.
        picked: list[tuple[str, float]] = [
            (self._labels[i], float(p))
            for i, p in enumerate(proba)
            if p >= 0.3 and self._labels[i] != "unspecified"
        ]
        if not picked:
            return SymptomExtraction(symptoms=["unspecified"], confidence=0.2)
        # Sort by proba desc, take top 5.
        picked.sort(key=lambda x: x[1], reverse=True)
        symptoms = [p[0] for p in picked[:5]]
        confidence = float(picked[0][1])
        # Component hint: prefer known, else use the component_map.
        component_hint = known_component
        if not component_hint and symptoms:
            component_hint = self._component_map.get(symptoms[0])
        return SymptomExtraction(
            symptoms=symptoms, component_hint=component_hint, confidence=confidence
        )
