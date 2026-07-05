"""Sentence-transformer embedder (v2.1).

Loaded automatically when `models/embeddings/` exists on disk and
contains a sentence-transformers model. Default: `all-MiniLM-L6-v2`
(384 dims, matches the existing `description_vector vector(384)` column).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from src.ml_runtime.interfaces import TextEmbedder

logger = logging.getLogger(__name__)

DEFAULT_MODEL_DIR = Path(os.getenv("EMBEDDING_MODEL_DIR", "models/embeddings"))


class SentenceTransformerTextEmbedder:
    name = "embeddings.sentence_transformer.v1"
    dim = 384

    def __init__(self, model_dir: Path = DEFAULT_MODEL_DIR):
        self.model_dir = Path(model_dir)
        self._model: Any = None
        self._load()

    def _load(self) -> None:
        if not self.model_dir.exists():
            raise FileNotFoundError(f"Embedding model not found at {self.model_dir}.")
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except ImportError as e:
            raise ImportError(
                "sentence-transformers is required to load the embedder."
            ) from e
        self._model = SentenceTransformer(str(self.model_dir))
        logger.info("loaded sentence-transformer embedder from %s", self.model_dir)

    def embed(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        arr = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, v)) for v in arr]
