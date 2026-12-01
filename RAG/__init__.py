"""Local-first hybrid retrieval-augmented generation primitives."""

from .config import RAGSettings
from .pipeline import RAGPipeline
from .types import SearchResult

__all__ = ["RAGPipeline", "RAGSettings", "SearchResult"]
