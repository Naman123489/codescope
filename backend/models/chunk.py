"""
chunk.py

Defines data models representing source code chunks for indexing and vector search.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True)
class Chunk:
    id: str
    name: str
    chunk_type: str  # "function" | "class" | "file"
    source_code: str
    file_path: Path
    language: str
    start_line: int
    end_line: int
    hash: str
    metadata: dict


@dataclass(slots=True, frozen=True)
class ChunkResult:
    file_path: Path
    chunks: list[Chunk]
