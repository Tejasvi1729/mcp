"""MCP tools that expose the existing local RAG pipeline."""

from __future__ import annotations

import atexit
import os
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Any

from mcp.server import MCPServer

from RAG import RAGPipeline
from RAG.docker_control import QdrantContainer
from RAG.loaders import SUPPORTED_EXTENSIONS


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
_lock = threading.RLock()
_pipeline: RAGPipeline | None = None

mcp = MCPServer("Project RAG MCP")


def _allowed_roots() -> tuple[Path, ...]:
    configured = os.getenv("RAG_ALLOWED_ROOTS", str(REPOSITORY_ROOT))
    roots = tuple(
        Path(part).expanduser().resolve()
        for part in configured.split(os.pathsep)
        if part.strip()
    )
    return roots or (REPOSITORY_ROOT,)


def _resolve_allowed_path(path: str) -> Path:
    candidate = Path(path).expanduser().resolve()
    if not any(candidate == root or root in candidate.parents for root in _allowed_roots()):
        raise ValueError("The requested path is outside configured RAG_ALLOWED_ROOTS.")
    return candidate


def _ready_pipeline() -> RAGPipeline:
    """Ensure Docker/Qdrant and collection indexes are ready before every operation."""
    global _pipeline
    QdrantContainer(quiet=True).ensure_running()
    if _pipeline is None:
        _pipeline = RAGPipeline()
    _pipeline.initialize(force=True)
    return _pipeline


@mcp.tool()
def initialize_rag() -> dict[str, str]:
    """Start Qdrant if needed and create or verify the RAG collection and indexes."""
    with _lock:
        _ready_pipeline()
    return {"status": "ready", "collection": _pipeline.settings.collection_name}


@mcp.tool()
def ingest_file(path: str) -> dict[str, Any]:
    """Index one supported file, including a chat-uploaded file when the host provides its local path."""
    source = _resolve_allowed_path(path)
    if not source.is_file():
        raise ValueError("path must refer to an existing file accessible to this MCP server.")
    if source.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {source.suffix or '(no extension)'}.")
    with _lock:
        result = _ready_pipeline().ingest_file(source)
    return asdict(result)


@mcp.tool()
def ingest_path(path: str, recursive: bool = True) -> dict[str, Any]:
    """Index a supported file or folder, optionally scanning folders recursively."""
    source = _resolve_allowed_path(path)
    with _lock:
        results = _ready_pipeline().ingest_path(source, recursive=recursive)
    return {"source": str(source), "documents_indexed": len(results), "results": [asdict(item) for item in results]}


@mcp.tool()
def search_knowledge(
    query: str,
    top_k: int = 5,
    source_path: str | None = None,
    content_type: str | None = None,
) -> dict[str, Any]:
    """Search indexed knowledge and return ranked evidence with source provenance."""
    if not query.strip():
        raise ValueError("query must not be empty.")
    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20.")
    allowed_source = str(_resolve_allowed_path(source_path)) if source_path else None
    with _lock:
        results = _ready_pipeline().retrieve(
            query,
            top_k=top_k,
            source_path=allowed_source,
            content_type=content_type,
        )
    return {"query": query, "result_count": len(results), "results": [asdict(item) for item in results]}


@mcp.tool()
def delete_source(path: str) -> dict[str, str]:
    """Remove indexed chunks for one source file; the original file is not deleted."""
    source = _resolve_allowed_path(path)
    with _lock:
        _ready_pipeline().delete_file(source)
    return {"status": "deleted_from_index", "source_path": str(source)}


@mcp.tool()
def stop_qdrant() -> dict[str, str]:
    """Stop only the Qdrant Docker container; preserve its volume and the RAG MCP process."""
    with _lock:
        stopped = QdrantContainer(quiet=True).stop()
    return {
        "status": "stopped" if stopped else "already_stopped",
        "note": "Only the Qdrant container was stopped. A later RAG tool call will start and initialize it again.",
    }


def main() -> None:
    """Run this local MCP server over stdio."""
    mcp.run()


def _close_pipeline() -> None:
    if _pipeline is not None:
        _pipeline.close()


atexit.register(_close_pipeline)


if __name__ == "__main__":
    main()
