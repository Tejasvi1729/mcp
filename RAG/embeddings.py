"""Local dense embeddings and model-token counting via FastEmbed."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
from fastembed import TextEmbedding


class LocalEmbedder:
    """Runs BGE embeddings and token counting in this Python process."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self.model_name = model_name
        self._encoder: TextEmbedding | None = None

    @property
    def encoder(self) -> TextEmbedding:
        if self._encoder is None:
            self._encoder = TextEmbedding(model_name=self.model_name)
        return self._encoder

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.astype(np.float32).tolist() for vector in self.encoder.embed(texts)]

    def embed_query(self, query: str) -> list[float]:
        vector = next(self.encoder.query_embed(query))
        return vector.astype(np.float32).tolist()

    def token_count(self, text: str) -> int:
        """Count the actual tokenizer IDs, including special tokens."""
        model = self.encoder.model
        ensure_tokenizer = getattr(model, "_ensure_tokenizer", None)
        if ensure_tokenizer is not None:
            ensure_tokenizer()
        tokenize = getattr(model, "tokenize", None)
        if tokenize is None:
            raise RuntimeError(
                "The selected FastEmbed model does not expose its tokenizer; "
                "cannot enforce the configured input-token ceiling safely."
            )
        return len(tokenize([text])[0].ids)

    def embed_units(self, texts: Iterable[str]) -> list[list[float]]:
        return self.embed_documents(list(texts))

