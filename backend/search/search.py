"""
search.py

Implements semantic search / retrieving relevant code chunks from ChromaDB.
Follows the pattern: Retriever -> SearchResult.
"""

from __future__ import annotations

from pathlib import Path

from backend.embeddings.embeddings import EmbeddingGenerator
from backend.vector_search.chroma_client import VectorDB
from backend.models.chunk import Chunk
from backend.models.search_result import SearchResult


class Retriever:
    """
    Retrieves relevant code chunks from ChromaDB for a natural language query.
    """

    __slots__ = (
        "_embeddings",
        "_db",
    )

    def __init__(self, embeddings: EmbeddingGenerator, db: VectorDB) -> None:
        self._embeddings = embeddings
        self._db = db

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        project_path: Path | str | None = None,
    ) -> SearchResult:
        """
        Embed the query and retrieve top relevant chunks from the database.
        """
        query_embedding = self._embeddings.generate_query(query)

        # Build metadata filter if project_path is specified
        where = None
        if project_path is not None:
            where = {"project_root": str(Path(project_path).resolve())}

        results = self._db.search(query_embedding, limit=limit, where=where)

        chunks: list[Chunk] = []
        scores: list[float] = []

        if results and "ids" in results and results["ids"]:
            ids = results["ids"][0]
            documents = results["documents"][0]
            metadatas = results["metadatas"][0]
            distances = results.get("distances", [[]])[0]

            for i in range(len(ids)):
                meta = metadatas[i]
                dist = distances[i] if i < len(distances) else 0.0
                score = 1.0 / (1.0 + dist)  # Map distance to similarity score

                chunk = Chunk(
                    id=ids[i],
                    name=meta.get("name", ""),
                    chunk_type=meta.get("chunk_type", "file"),
                    source_code=documents[i],
                    file_path=Path(meta.get("file_path", "")),
                    language=meta.get("language", "python"),
                    start_line=int(meta.get("start_line", 1)),
                    end_line=int(meta.get("end_line", 1)),
                    hash=meta.get("hash", ""),
                    metadata=meta,
                )
                chunks.append(chunk)
                scores.append(score)

        return SearchResult(chunks=chunks, scores=scores)
