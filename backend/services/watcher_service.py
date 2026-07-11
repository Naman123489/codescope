"""
watcher_service.py

Manages active directory watchers for multiple projects, enabling lifecycle control.
"""

from __future__ import annotations

from pathlib import Path
import logging

from backend.watcher.watcher import FileWatcher
from backend.vector_search.chroma_client import VectorDB
from backend.parser.parser import Parser
from backend.chunker.chunker import Chunker
from backend.embeddings.embeddings import EmbeddingGenerator

logger = logging.getLogger("codescope.watcher_service")


class WatcherService:
    """
    Manages background FileWatchers for indexed projects.
    """

    __slots__ = (
        "_db",
        "_parser",
        "_chunker",
        "_embeddings",
        "_watchers",
    )

    def __init__(
        self,
        db: VectorDB,
        embeddings: EmbeddingGenerator,
    ) -> None:
        self._db = db
        self._parser = Parser()
        self._chunker = Chunker()
        self._embeddings = embeddings
        self._watchers: dict[str, FileWatcher] = {}

    def start_watcher(self, project_path: Path | str) -> None:
        """
        Start watching a project directory if it is not already being watched.
        """
        project_path = Path(project_path).resolve()
        project_key = str(project_path)

        if project_key in self._watchers:
            logger.debug(f"Watcher already active for: {project_path}")
            return

        try:
            watcher = FileWatcher(
                project_root=project_path,
                db=self._db,
                parser=self._parser,
                chunker=self._chunker,
                embedding_generator=self._embeddings,
            )
            watcher.start()
            self._watchers[project_key] = watcher
            logger.info(f"Started background file watcher for: {project_path}")
        except Exception as e:
            logger.error(
                f"Failed to start file watcher for {project_path}: {e}"
            )

    def stop_watcher(self, project_path: Path | str) -> None:
        """
        Stop watching a specific project directory.
        """
        project_path = Path(project_path).resolve()
        project_key = str(project_path)

        if (watcher := self._watchers.pop(project_key, None)) is not None:
            watcher.stop()
            logger.info(f"Stopped file watcher for: {project_path}")

    def stop_all(self) -> None:
        """
        Stop all running file watchers.
        """
        for project_key, watcher in list(self._watchers.items()):
            try:
                watcher.stop()
                logger.info(f"Stopped file watcher for: {project_key}")
            except Exception as e:
                logger.error(
                    f"Error stopping file watcher for {project_key}: {e}"
                )
        self._watchers.clear()
