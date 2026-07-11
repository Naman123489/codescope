"""
search_result.py

Defines the data model representing the results of a semantic search query.
"""

from __future__ import annotations

from dataclasses import dataclass
from backend.models.chunk import Chunk


@dataclass(slots=True, frozen=True)
class SearchResult:
    chunks: list[Chunk]
    scores: list[float]
