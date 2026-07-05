"""Hash-based text embedder (v2 default, deterministic, no model).

`// ML-DEFERRABLE`: replaced by `sentence_transformer.py` once
`models/embeddings/` exists. The output is always a 384-dim list.
"""

from __future__ import annotations

import hashlib
import math

from src.ml_runtime.interfaces import TextEmbedder


class HashTextEmbedder:
    """Deterministic 384-dim embedding from text via SHA-256.

    The values are real (not just 0/1) so cosine similarity produces
    usable rankings. It is *not* semantically meaningful — for that,
    drop in a sentence-transformer model (see sentence_transformer.py).
    """

    name = "embeddings.hash.v1"
    dim = 384

    def embed(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self.dim
            # SHA-256 gives us 32 bytes = 256 bits. Repeat with a counter
            # to fill 384 dims.
            for i in range((self.dim + 31) // 32):
                digest = hashlib.sha256(f"{i}:{text}".encode("utf-8")).digest()
                for j, b in enumerate(digest):
                    idx = i * 32 + j
                    if idx >= self.dim:
                        break
                    # Map byte 0..255 to roughly -1..1.
                    vec[idx] = (b / 127.5) - 1.0
            # L2-normalize so cosine == dot product.
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            vec = [x / norm for x in vec]
            out.append(vec)
        return out
