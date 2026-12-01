"""Semantic-first variable-length chunking using adjacent-unit similarity."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass

import numpy as np

from .config import RAGSettings
from .embeddings import LocalEmbedder
from .types import ContentUnit, LoadedDocument, RAGChunk

CHUNKER_VERSION = "semantic-adjacent-cosine-v1"
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[\"'“‘(\[A-Z0-9])")


@dataclass(frozen=True, slots=True)
class _PreparedUnit:
    unit: ContentUnit
    group_id: int


class SemanticChunker:
    """Find topic shifts between sentence/structure units, not target sizes."""

    def __init__(self, embedder: LocalEmbedder, settings: RAGSettings) -> None:
        self.embedder = embedder
        self.settings = settings

    def chunk(self, document: LoadedDocument) -> list[RAGChunk]:
        prepared: list[_PreparedUnit] = []
        for group_id, source_unit in enumerate(document.units):
            for split_unit in self._make_meaning_units(source_unit):
                prepared.append(_PreparedUnit(split_unit, group_id))
        if not prepared:
            return []

        unit_vectors = self.embedder.embed_units([item.unit.text for item in prepared])
        similarities = [
            self._cosine(unit_vectors[index - 1], unit_vectors[index])
            for index in range(1, len(unit_vectors))
        ]
        threshold = self._document_threshold(similarities)

        groups: list[list[_PreparedUnit]] = []
        current: list[_PreparedUnit] = []
        for index, item in enumerate(prepared):
            if not current:
                current = [item]
                continue
            previous = current[-1]
            section_changed = item.unit.section != previous.unit.section
            separate_code_symbols = (
                item.unit.kind == "code"
                and previous.unit.kind == "code"
                and item.group_id != previous.group_id
            )
            semantic_shift = (
                item.unit.kind != "code"
                and previous.unit.kind != "code"
                and similarities[index - 1] < threshold
            )
            candidate = [*current, item]
            exceeds_limit = self._count_chunk_tokens(candidate) > self.settings.max_embedding_tokens
            if section_changed or separate_code_symbols or semantic_shift or exceeds_limit:
                groups.append(current)
                current = [item]
            else:
                current.append(item)
        if current:
            groups.append(current)

        chunks: list[RAGChunk] = []
        for index, group in enumerate(groups):
            section = next((item.unit.section for item in group if item.unit.section), "")
            body = "\n\n".join(item.unit.text for item in group).strip()
            text = f"{section}\n\n{body}" if section and section not in body else body
            token_count = self.embedder.token_count(text)
            if token_count > self.settings.max_embedding_tokens:
                # Guard against metadata/heading text pushing a chunk over the cap.
                for fragment in self._split_by_token_limit(text):
                    chunks.append(self._build_chunk(document, fragment, section, len(chunks), self.embedder.token_count(fragment)))
                continue
            chunks.append(self._build_chunk(document, text, section, len(chunks), token_count))
        return chunks

    def _make_meaning_units(self, source: ContentUnit) -> list[ContentUnit]:
        text = source.text.strip()
        if source.kind == "code":
            if self.embedder.token_count(text) <= self.settings.max_embedding_tokens:
                return [source]
            return [
                ContentUnit(fragment, source.section, "code")
                for fragment in self._split_code(text)
            ]

        sentences = [part.strip() for part in _SENTENCE_BOUNDARY.split(text) if part.strip()]
        if not sentences:
            sentences = [text]
        result: list[ContentUnit] = []
        for sentence in sentences:
            fragments = self._split_by_token_limit(sentence)
            result.extend(ContentUnit(fragment, source.section, "prose") for fragment in fragments)
        return result

    def _split_code(self, text: str) -> list[str]:
        lines = text.splitlines()
        logical_blocks = [block for block in re.split(r"\n\s*\n", text) if block.strip()]
        pieces: list[str] = []
        current = ""
        for block in logical_blocks or lines:
            candidate = f"{current}\n\n{block}".strip() if current else block.strip()
            if current and self.embedder.token_count(candidate) > self.settings.max_embedding_tokens:
                pieces.append(current)
                current = ""
            if self.embedder.token_count(block) > self.settings.max_embedding_tokens:
                if current:
                    pieces.append(current)
                    current = ""
                pieces.extend(self._split_by_token_limit(block))
            else:
                current = f"{current}\n\n{block}".strip() if current else block.strip()
        if current:
            pieces.append(current)
        return pieces

    def _split_by_token_limit(self, text: str) -> list[str]:
        if self.embedder.token_count(text) <= self.settings.max_embedding_tokens:
            return [text]
        words = text.split()
        if not words:
            return [text[: self.settings.max_embedding_tokens]]
        pieces: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and self.embedder.token_count(candidate) > self.settings.max_embedding_tokens:
                pieces.append(current)
                current = word
            else:
                current = candidate
            if self.embedder.token_count(current) > self.settings.max_embedding_tokens:
                # A single pathological token/URL: split by characters to preserve the cap.
                pieces.extend(self._split_long_token(current))
                current = ""
        if current:
            pieces.append(current)
        return pieces

    def _split_long_token(self, text: str) -> list[str]:
        pieces: list[str] = []
        start = 0
        while start < len(text):
            end = min(len(text), start + self.settings.max_embedding_tokens)
            while end > start and self.embedder.token_count(text[start:end]) > self.settings.max_embedding_tokens:
                end -= max(1, (end - start) // 8)
            pieces.append(text[start:end])
            start = end
        return pieces

    def _count_chunk_tokens(self, items: list[_PreparedUnit]) -> int:
        body = "\n\n".join(item.unit.text for item in items)
        section = next((item.unit.section for item in items if item.unit.section), "")
        text = f"{section}\n\n{body}" if section and section not in body else body
        return self.embedder.token_count(text)

    @staticmethod
    def _document_threshold(similarities: list[float]) -> float:
        if not similarities:
            return 0.35
        values = np.asarray(similarities, dtype=np.float32)
        # A relative cut threshold adapts to the document's own cohesion.
        threshold = float(values.mean() - 0.5 * values.std())
        return min(0.8, max(0.25, threshold))

    @staticmethod
    def _cosine(left: list[float], right: list[float]) -> float:
        left_array = np.asarray(left, dtype=np.float32)
        right_array = np.asarray(right, dtype=np.float32)
        denominator = float(np.linalg.norm(left_array) * np.linalg.norm(right_array))
        if denominator == 0:
            return 0.0
        return float(np.dot(left_array, right_array) / denominator)

    def _build_chunk(
        self,
        document: LoadedDocument,
        text: str,
        section: str,
        index: int,
        token_count: int,
    ) -> RAGChunk:
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        chunk_id = str(uuid.uuid5(uuid.UUID(document.document_id), f"{index}:{content_hash}"))
        return RAGChunk(
            chunk_id=chunk_id,
            document_id=document.document_id,
            text=text,
            source_path=document.source_path,
            section_or_symbol=section,
            chunk_index=index,
            content_hash=content_hash,
            content_type=document.content_type,
            chunker_version=CHUNKER_VERSION,
            embedding_model=self.settings.embedding_model,
            token_count=token_count,
        )

