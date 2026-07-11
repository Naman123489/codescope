"""
indexing_service.py

Coordinates the CodeScope scanning and indexing pipeline.
Scanner -> Parser -> Chunker -> Embeddings -> Vector DB.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import logging

from backend.scanner.scanner import Scanner
from backend.parser.parser import Parser
from backend.chunker.chunker import Chunker
from backend.embeddings.embeddings import EmbeddingGenerator
from backend.vector_search.chroma_client import VectorDB

logger = logging.getLogger("codescope.indexing")


class IndexingService:
    """
    Coordinates scanning, parsing, chunking, embedding, and indexing in ChromaDB.
    """

    __slots__ = (
        "_scanner",
        "_parser",
        "_chunker",
        "_embeddings",
        "_db",
        "last_index_time",
        "indexed_files_count",
    )

    def __init__(
        self,
        db: VectorDB,
        embeddings: EmbeddingGenerator,
    ) -> None:
        self._scanner = Scanner()
        self._parser = Parser()
        self._chunker = Chunker()
        self._embeddings = embeddings
        self._db = db
        self.last_index_time: datetime | None = None
        self.indexed_files_count: int = 0

    def index_project(self, project_path: Path | str) -> dict:
        """
        Run the complete indexing pipeline on a project directory.
        Only indexes files whose SHA256 hashes differ from those in the DB.
        """
        project_path = Path(project_path).resolve()

        # Step 1: Scan project directory
        scan_result = self._scanner.scan(project_path)

        newly_indexed = 0
        total_files = len(scan_result.files)

        for file_meta in scan_result.files:
            file_path = file_meta.absolute_path
            new_hash = file_meta.sha256

            # Check if file has changed
            try:
                db_res = self._db.get(
                    where={"file_path": str(file_path)}, limit=1
                )
                if db_res and db_res.get("metadatas"):
                    old_hash = db_res["metadatas"][0].get("hash")
                    if old_hash == new_hash:
                        # Unchanged, skip re-indexing
                        continue
            except Exception as e:
                logger.warning(
                    f"Error looking up hash for {file_path} during index: {e}"
                )

            # File has changed or is new: execute pipeline
            try:
                # Parse
                parse_result = self._parser.parse_file(file_path, new_hash)

                # Chunk
                chunk_result = self._chunker.chunk(parse_result)

                # Embed
                embedding_result = self._embeddings.generate(
                    chunk_result.chunks
                )

                # Inject project_root and update path in metadata
                for chunk in embedding_result.chunks:
                    chunk.metadata["project_root"] = str(project_path)

                # Delete existing chunks for this file
                self._db.delete(file_path=file_path)

                # Insert new chunks
                if embedding_result.chunks:
                    self._db.insert(
                        ids=[c.id for c in embedding_result.chunks],
                        embeddings=embedding_result.embeddings,
                        documents=[
                            c.source_code for c in embedding_result.chunks
                        ],
                        metadatas=[c.metadata for c in embedding_result.chunks],
                    )

                newly_indexed += 1
            except Exception as e:
                logger.error(f"Failed to index file {file_path}: {e}")

        # Update stats
        self.last_index_time = datetime.now()
        # Retrieve actual database file count for this project root
        db_stats = self._db.get(where={"project_root": str(project_path)})
        # Since we might have multiple chunks per file, count unique file paths in db
        unique_files = set()
        if db_stats and db_stats.get("metadatas"):
            for meta in db_stats["metadatas"]:
                unique_files.add(meta.get("file_path"))
        self.indexed_files_count = len(unique_files)

        return {
            "project_root": str(project_path),
            "total_files_scanned": total_files,
            "newly_indexed_files": newly_indexed,
            "total_indexed_files": self.indexed_files_count,
            "last_index_time": self.last_index_time.isoformat()
            if self.last_index_time
            else None,
        }
