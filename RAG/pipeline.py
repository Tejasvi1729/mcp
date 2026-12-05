"""High-level ingestion and retrieval API for the local hybrid RAG pipeline."""

from __future__ import annotations

from pathlib import Path

from qdrant_client import models

from .chunking import SemanticChunker
from .config import RAGSettings
from .embeddings import LocalEmbedder
from .loaders import DocumentLoader, iter_supported_files
from .store import QdrantStore
from .types import IngestResult, SearchResult


class RAGPipeline:
    """Compose document loaders, semantic chunking, FastEmbed, and Qdrant."""

    def __init__(
        self,
        settings: RAGSettings | None = None,
        *,
        loader: DocumentLoader | None = None,
        embedder: LocalEmbedder | None = None,
        store: QdrantStore | None = None,
    ) -> None:
        self.settings = settings or RAGSettings.from_environment()
        self.loader = loader or DocumentLoader()
        self.embedder = embedder or LocalEmbedder(self.settings.embedding_model)
        self.chunker = SemanticChunker(self.embedder, self.settings)
        self.store = store or QdrantStore(self.settings)
        self._initialized = False

    def initialize(self, *, force: bool = False) -> None:
        """Create the collection and required payload indexes if absent."""
        if force or not self._initialized:
            self.store.ensure_collection()
            self._initialized = True

    def ingest_file(self, path: str | Path) -> IngestResult:
        document = self.loader.load(path)
        self.initialize()
        chunks = self.chunker.chunk(document)
        if not chunks:
            self.store.delete_document(document.document_id)
            return IngestResult(
                source_path=document.source_path,
                document_id=document.document_id,
                chunks_written=0,
                content_hash=document.content_hash,
            )
        vectors = self.embedder.embed_documents([chunk.text for chunk in chunks])
        count = self.store.replace_document(chunks, vectors)
        return IngestResult(
            source_path=document.source_path,
            document_id=document.document_id,
            chunks_written=count,
            content_hash=document.content_hash,
        )

    def ingest_path(self, path: str | Path, *, recursive: bool = True) -> list[IngestResult]:
        files = iter_supported_files(path, recursive=recursive)
        if not files:
            raise ValueError(f"No supported files found at {Path(path).expanduser().resolve()}")
        self.initialize()
        return [self.ingest_file(file_path) for file_path in files]

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        source_path: str | None = None,
        content_type: str | None = None,
    ) -> list[SearchResult]:
        self.initialize()
        query_filter = self._build_filter(source_path=source_path, content_type=content_type)
        return self.store.search_hybrid(
            query=query,
            dense_vector=self.embedder.embed_query(query),
            top_k=top_k,
            query_filter=query_filter,
        )

    def delete_file(self, path: str | Path) -> None:
        """Remove all chunks for a source path from the local collection."""
        source = str(Path(path).expanduser().resolve())
        self.initialize()
        self.store.client.delete(
            collection_name=self.settings.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[models.FieldCondition(key="source_path", match=models.MatchValue(value=source))]
                )
            ),
            wait=True,
        )

    @staticmethod
    def _build_filter(
        *, source_path: str | None, content_type: str | None
    ) -> models.Filter | None:
        conditions = []
        if source_path:
            conditions.append(
                models.FieldCondition(
                    key="source_path",
                    match=models.MatchValue(value=str(Path(source_path).expanduser().resolve())),
                )
            )
        if content_type:
            conditions.append(
                models.FieldCondition(
                    key="content_type",
                    match=models.MatchValue(value=content_type.lower().lstrip(".")),
                )
            )
        return models.Filter(must=conditions) if conditions else None

    def close(self) -> None:
        self.store.close()

    def __enter__(self) -> "RAGPipeline":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

