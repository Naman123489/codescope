"""
embedding_result.py

Defines the data model representing the result of generating embeddings for code chunks.
"""

from __future__ import annotations

from dataclasses import dataclass
from backend.models.chunk import Chunk


@dataclass(slots=True, frozen=True)
class EmbeddingResult:
    chunks: list[Chunk]
    embeddings: list[list[float]]
