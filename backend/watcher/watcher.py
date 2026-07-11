"""
watcher.py

Watchdog-based file watcher for incremental indexing in CodeScope.
Monitors directory changes, checks SHA256 hashes, and updates ChromaDB.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from backend.scanner.filters import FileFilter
from backend.scanner.hashes import HashGenerator
from backend.parser.parser import Parser
from backend.chunker.chunker import Chunker
from backend.embeddings.embeddings import EmbeddingGenerator
from backend.vector_search.chroma_client import VectorDB

logger = logging.getLogger("codescope.watcher")


class IncrementalIndexHandler(FileSystemEventHandler):
    """
    Handles file system events for incremental indexing.
    """

    def __init__(
        self,
        project_root: Path,
        db: VectorDB,
        parser: Parser,
        chunker: Chunker,
        embedding_generator: EmbeddingGenerator,
    ) -> None:
        self.project_root = Path(project_root).resolve()
        self.db = db
        self.parser = parser
        self.chunker = chunker
        self.embedding_generator = embedding_generator
        self.file_filter = FileFilter()
        self.hash_generator = HashGenerator()

    def on_modified(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        self._process_file_change(Path(event.src_path))

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        self._process_file_change(Path(event.src_path))

    def on_deleted(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        self._process_file_deletion(Path(event.src_path))

    def _process_file_change(self, file_path: Path) -> None:
        file_path = file_path.resolve()

        # Check if the file is supported and not in ignored directories
        filtered = self.file_filter.filter([file_path])
        if not filtered:
            return

        # Wait briefly to ensure file write is finished
        time.sleep(0.1)

        try:
            if not file_path.exists():
                return

            new_hash = self.hash_generator.generate(file_path)
        except Exception as e:
            logger.error(
                f"Error generating hash for changed file {file_path}: {e}"
            )
            return

        # Query existing metadata in ChromaDB to check the hash
        try:
            # We look up using file_path string in ChromaDB
            db_res = self.db.get(where={"file_path": str(file_path)}, limit=1)
            if db_res and db_res.get("metadatas"):
                old_hash = db_res["metadatas"][0].get("hash")
                if old_hash == new_hash:
                    # Hash unchanged, skip indexing
                    logger.debug(f"Skipping unchanged file: {file_path}")
                    return
        except Exception as e:
            logger.warning(
                f"Error retrieving existing hash for {file_path}: {e}"
            )

        logger.info(f"Incrementally re-indexing file: {file_path}")

        try:
            # Parse
            parse_result = self.parser.parse_file(file_path, new_hash)

            # Chunk
            chunk_result = self.chunker.chunk(parse_result)

            # Embed
            embedding_result = self.embedding_generator.generate(
                chunk_result.chunks
            )

            # Inject project_root and update path in metadata
            for chunk in embedding_result.chunks:
                chunk.metadata["project_root"] = str(self.project_root)

            # Delete old chunks
            self.db.delete(file_path=file_path)

            # Insert new chunks
            if embedding_result.chunks:
                self.db.insert(
                    ids=[c.id for c in embedding_result.chunks],
                    embeddings=embedding_result.embeddings,
                    documents=[c.source_code for c in embedding_result.chunks],
                    metadatas=[c.metadata for c in embedding_result.chunks],
                )
            logger.info(
                f"Successfully re-indexed {file_path} ({len(embedding_result.chunks)} chunks)"
            )
        except Exception as e:
            logger.error(f"Error re-indexing file {file_path}: {e}")

    def _process_file_deletion(self, file_path: Path) -> None:
        file_path = file_path.resolve()
        logger.info(f"Processing deleted file: {file_path}")
        try:
            self.db.delete(file_path=file_path)
            logger.info(
                f"Successfully deleted chunks for file {file_path} from database"
            )
        except Exception as e:
            logger.error(
                f"Error deleting chunks for file {file_path} from database: {e}"
            )


class FileWatcher:
    """
    Monitors a directory for file changes and triggers incremental indexing.
    """

    __slots__ = (
        "_project_root",
        "_handler",
        "_observer",
    )

    def __init__(
        self,
        project_root: Path | str,
        db: VectorDB,
        parser: Parser,
        chunker: Chunker,
        embedding_generator: EmbeddingGenerator,
    ) -> None:
        self._project_root = Path(project_root).resolve()
        self._handler = IncrementalIndexHandler(
            project_root=self._project_root,
            db=db,
            parser=parser,
            chunker=chunker,
            embedding_generator=embedding_generator,
        )
        self._observer = Observer()
        # Schedule watchdog to watch directory recursively
        self._observer.schedule(
            self._handler, path=str(self._project_root), recursive=True
        )

    def start(self) -> None:
        """Start the background file watcher."""
        self._observer.start()
        logger.info(f"Watcher started for: {self._project_root}")

    def stop(self) -> None:
        """Stop the background file watcher."""
        self._observer.stop()
        self._observer.join()
        logger.info(f"Watcher stopped for: {self._project_root}")
