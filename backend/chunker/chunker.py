"""
chunker.py

Chunks parsed files into function-level and class-level chunks.
Follows the pipeline pattern: Function Chunker -> Class Chunker -> ChunkResult.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from backend.models.parse_result import ParseResult
from backend.models.chunk import Chunk, ChunkResult


class FunctionChunker:
    """
    Extracts chunks from parsed function nodes.
    """

    __slots__ = ()

    def chunk(self, parse_result: ParseResult) -> list[Chunk]:
        chunks = []
        for fn in parse_result.functions:
            fn_hash = hashlib.sha256(fn.source_code.encode("utf-8")).hexdigest()
            # ID: SHA256 of file path, start line, and function name
            id_str = f"{parse_result.file_path}:{fn.start_line}:{fn.name}"
            chunk_id = hashlib.sha256(id_str.encode("utf-8")).hexdigest()

            metadata = {
                "name": fn.name,
                "chunk_type": "function",
                "file_path": str(parse_result.file_path),
                "language": parse_result.language,
                "start_line": fn.start_line,
                "end_line": fn.end_line,
                "hash": fn_hash,
            }

            chunks.append(
                Chunk(
                    id=chunk_id,
                    name=fn.name,
                    chunk_type="function",
                    source_code=fn.source_code,
                    file_path=parse_result.file_path,
                    language=parse_result.language,
                    start_line=fn.start_line,
                    end_line=fn.end_line,
                    hash=fn_hash,
                    metadata=metadata,
                )
            )
        return chunks


class ClassChunker:
    """
    Extracts chunks from parsed class nodes.
    """

    __slots__ = ()

    def chunk(self, parse_result: ParseResult) -> list[Chunk]:
        chunks = []
        for cls in parse_result.classes:
            cls_hash = hashlib.sha256(cls.source_code.encode("utf-8")).hexdigest()
            # ID: SHA256 of file path, start line, and class name
            id_str = f"{parse_result.file_path}:{cls.start_line}:{cls.name}"
            chunk_id = hashlib.sha256(id_str.encode("utf-8")).hexdigest()

            metadata = {
                "name": cls.name,
                "chunk_type": "class",
                "file_path": str(parse_result.file_path),
                "language": parse_result.language,
                "start_line": cls.start_line,
                "end_line": cls.end_line,
                "hash": cls_hash,
            }

            chunks.append(
                Chunk(
                    id=chunk_id,
                    name=cls.name,
                    chunk_type="class",
                    source_code=cls.source_code,
                    file_path=parse_result.file_path,
                    language=parse_result.language,
                    start_line=cls.start_line,
                    end_line=cls.end_line,
                    hash=cls_hash,
                    metadata=metadata,
                )
            )
        return chunks


class Chunker:
    """
    Orchestrates the chunking pipeline.
    """

    __slots__ = (
        "_function_chunker",
        "_class_chunker",
    )

    def __init__(self) -> None:
        self._function_chunker = FunctionChunker()
        self._class_chunker = ClassChunker()

    def chunk(self, parse_result: ParseResult) -> ChunkResult:
        # Collect function and class chunks
        chunks = self._function_chunker.chunk(parse_result)
        chunks.extend(self._class_chunker.chunk(parse_result))

        # Fallback to file-level chunk if no sub-structures are found
        if not chunks:
            # Try to read file source code to chunk it
            try:
                with parse_result.file_path.open(
                    "r", encoding="utf-8", errors="ignore"
                ) as f:
                    source_code = f.read()
            except Exception:
                source_code = ""

            if source_code.strip():
                file_hash = parse_result.sha256
                id_str = f"{parse_result.file_path}:1:file"
                chunk_id = hashlib.sha256(id_str.encode("utf-8")).hexdigest()

                metadata = {
                    "name": parse_result.file_path.name,
                    "chunk_type": "file",
                    "file_path": str(parse_result.file_path),
                    "language": parse_result.language,
                    "start_line": 1,
                    "end_line": len(source_code.splitlines()) or 1,
                    "hash": file_hash,
                }

                chunks.append(
                    Chunk(
                        id=chunk_id,
                        name=parse_result.file_path.name,
                        chunk_type="file",
                        source_code=source_code,
                        file_path=parse_result.file_path,
                        language=parse_result.language,
                        start_line=1,
                        end_line=len(source_code.splitlines()) or 1,
                        hash=file_hash,
                        metadata=metadata,
                    )
                )

        return ChunkResult(file_path=parse_result.file_path, chunks=chunks)
