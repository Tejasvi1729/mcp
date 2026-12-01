"""Small typed records shared between ingestion, chunking, and retrieval."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ContentUnit:
    text: str
    section: str = ""
    kind: str = "prose"


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    source_path: str
    document_id: str
    content_type: str
    units: tuple[ContentUnit, ...]
    content_hash: str


@dataclass(frozen=True, slots=True)
class RAGChunk:
    chunk_id: str
    document_id: str
    text: str
    source_path: str
    section_or_symbol: str
    chunk_index: int
    content_hash: str
    content_type: str
    chunker_version: str
    embedding_model: str
    token_count: int


@dataclass(frozen=True, slots=True)
class SearchResult:
    chunk_id: str
    text: str
    source_path: str
    document_id: str
    section_or_symbol: str
    chunk_index: int
    content_type: str
    score: float
    metadata: dict[str, object]


@dataclass(frozen=True, slots=True)
class IngestResult:
    source_path: str
    document_id: str
    chunks_written: int
    content_hash: str

