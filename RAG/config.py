"""Runtime settings for the local RAG pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RAGSettings:
    qdrant_url: str = "http://127.0.0.1:6333"
    collection_name: str = "project_knowledge"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dimensions: int = 384
    max_embedding_tokens: int = 480
    prefetch_limit: int = 20
    default_top_k: int = 5
    qdrant_timeout_seconds: int = 30

    def __post_init__(self) -> None:
        if self.embedding_dimensions < 1:
            raise ValueError("embedding_dimensions must be positive.")
        if self.max_embedding_tokens < 1:
            raise ValueError("max_embedding_tokens must be positive.")
        if self.prefetch_limit < 1 or self.default_top_k < 1:
            raise ValueError("Retrieval candidate and result limits must be positive.")

    @classmethod
    def from_environment(cls) -> "RAGSettings":
        """Read optional overrides while keeping the local setup zero-config."""
        defaults = cls()
        return cls(
            qdrant_url=os.getenv("QDRANT_URL", defaults.qdrant_url),
            collection_name=os.getenv("RAG_COLLECTION", defaults.collection_name),
            embedding_model=os.getenv("RAG_EMBEDDING_MODEL", defaults.embedding_model),
            embedding_dimensions=int(
                os.getenv("RAG_EMBEDDING_DIMENSIONS", str(defaults.embedding_dimensions))
            ),
            max_embedding_tokens=int(
                os.getenv("RAG_MAX_EMBEDDING_TOKENS", str(defaults.max_embedding_tokens))
            ),
            prefetch_limit=int(os.getenv("RAG_PREFETCH_LIMIT", str(defaults.prefetch_limit))),
            default_top_k=int(os.getenv("RAG_TOP_K", str(defaults.default_top_k))),
            qdrant_timeout_seconds=int(
                os.getenv("QDRANT_TIMEOUT_SECONDS", str(defaults.qdrant_timeout_seconds))
            ),
        )
