"""Qdrant collection lifecycle, indexing, idempotent updates, and hybrid search."""

from __future__ import annotations

from collections.abc import Sequence

from qdrant_client import QdrantClient, models

from .config import RAGSettings
from .types import RAGChunk, SearchResult


class QdrantStore:
    def __init__(self, settings: RAGSettings, client: QdrantClient | None = None) -> None:
        self.settings = settings
        self.client = client or QdrantClient(
            url=settings.qdrant_url,
            timeout=settings.qdrant_timeout_seconds,
        )

    def ensure_collection(self) -> None:
        name = self.settings.collection_name
        if not self.client.collection_exists(name):
            self.client.create_collection(
                collection_name=name,
                vectors_config={
                    "dense": models.VectorParams(
                        size=self.settings.embedding_dimensions,
                        distance=models.Distance.COSINE,
                    )
                },
            )
        self.client.create_payload_index(
            collection_name=name,
            field_name="text",
            field_schema=models.TextIndexParams(
                type=models.TextIndexType.TEXT,
                tokenizer=models.TokenizerType.WORD,
                lowercase=True,
                scoring=True,
            ),
            wait=True,
        )
        for field_name in ("source_path", "document_id", "content_type"):
            self.client.create_payload_index(
                collection_name=name,
                field_name=field_name,
                field_schema=models.PayloadSchemaType.KEYWORD,
                wait=True,
            )

    def replace_document(self, chunks: Sequence[RAGChunk], vectors: Sequence[list[float]]) -> int:
        if len(chunks) != len(vectors):
            raise ValueError("There must be exactly one dense vector per chunk.")
        if not chunks:
            return 0
        document_id = chunks[0].document_id
        if any(chunk.document_id != document_id for chunk in chunks):
            raise ValueError("replace_document only accepts chunks from one document.")

        points = [
            models.PointStruct(
                id=chunk.chunk_id,
                vector={"dense": vector},
                payload={
                    "text": chunk.text,
                    "source_path": chunk.source_path,
                    "document_id": chunk.document_id,
                    "section_or_symbol": chunk.section_or_symbol,
                    "chunk_index": chunk.chunk_index,
                    "content_hash": chunk.content_hash,
                    "content_type": chunk.content_type,
                    "chunker_version": chunk.chunker_version,
                    "embedding_model": chunk.embedding_model,
                    "token_count": chunk.token_count,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self.client.upsert(
            collection_name=self.settings.collection_name,
            points=points,
            wait=True,
        )
        self._delete_stale_chunks(document_id, {chunk.chunk_id for chunk in chunks})
        return len(points)

    def delete_document(self, document_id: str) -> None:
        self.client.delete(
            collection_name=self.settings.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))]
                )
            ),
            wait=True,
        )

    def search_hybrid(
        self,
        query: str,
        dense_vector: list[float],
        *,
        top_k: int | None = None,
        query_filter: models.Filter | None = None,
    ) -> list[SearchResult]:
        if not query.strip():
            raise ValueError("Search query must not be empty.")
        limit = self.settings.default_top_k if top_k is None else top_k
        if limit < 1:
            raise ValueError("top_k must be at least 1.")
        prefetch_limit = max(self.settings.prefetch_limit, limit)
        result = self.client.query_points(
            collection_name=self.settings.collection_name,
            prefetch=[
                models.Prefetch(
                    query=dense_vector,
                    using="dense",
                    limit=prefetch_limit,
                    filter=query_filter,
                ),
                models.Prefetch(
                    query=models.TextQuery(text=query),
                    using="text",
                    limit=prefetch_limit,
                    filter=query_filter,
                ),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )
        results: list[SearchResult] = []
        for point in result.points:
            payload = point.payload or {}
            results.append(
                SearchResult(
                    chunk_id=str(point.id),
                    text=str(payload.get("text", "")),
                    source_path=str(payload.get("source_path", "")),
                    document_id=str(payload.get("document_id", "")),
                    section_or_symbol=str(payload.get("section_or_symbol", "")),
                    chunk_index=int(payload.get("chunk_index", 0)),
                    content_type=str(payload.get("content_type", "")),
                    score=float(point.score or 0.0),
                    metadata=payload,
                )
            )
        return results

    def _delete_stale_chunks(self, document_id: str, keep_ids: set[str]) -> None:
        query_filter = models.Filter(
            must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))]
        )
        stale_ids: list[str | int] = []
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.settings.collection_name,
                scroll_filter=query_filter,
                limit=256,
                offset=offset,
                with_payload=False,
                with_vectors=False,
            )
            stale_ids.extend(point.id for point in points if str(point.id) not in keep_ids)
            if offset is None:
                break
        if stale_ids:
            self.client.delete(
                collection_name=self.settings.collection_name,
                points_selector=models.PointIdsList(points=stale_ids),
                wait=True,
            )

    def close(self) -> None:
        self.client.close()

