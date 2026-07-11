"""
chroma_client.py

ChromaDB wrapper providing persistent vector storage for CodeScope.
Supports insert, update, delete (including by file path), and query operations.
"""

from __future__ import annotations

from pathlib import Path
import chromadb
from chromadb.config import Settings

from backend.config.config import CHROMA_DB_DIR


class VectorDB:
    """
    Wrapper class around the ChromaDB Persistent Client.
    """

    __slots__ = (
        "_client",
        "_collection",
    )

    def __init__(
        self,
        db_path: Path | str = CHROMA_DB_DIR,
        collection_name: str = "codescope",
    ) -> None:
        db_path = str(Path(db_path).resolve())
        self._client = chromadb.PersistentClient(path=db_path)
        self._collection = self._client.get_or_create_collection(
            name=collection_name
        )

    def insert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        """
        Insert new items into the ChromaDB collection.
        """
        if not ids:
            return
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def update(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        """
        Update existing items in the ChromaDB collection.
        """
        if not ids:
            return
        self._collection.update(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        """
        Upsert items in the ChromaDB collection.
        """
        if not ids:
            return
        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def delete(
        self,
        ids: list[str] | None = None,
        file_path: Path | str | None = None,
    ) -> None:
        """
        Delete items by IDs or by metadata filter (e.g. file_path).
        """
        if ids is not None:
            if not ids:
                return
            self._collection.delete(ids=ids)
        elif file_path is not None:
            self._collection.delete(where={"file_path": str(file_path)})

    def get(
        self,
        where: dict | None = None,
        limit: int | None = None,
    ) -> dict:
        """
        Retrieve items from the collection matching the metadata query.
        """
        kwargs = {}
        if where is not None:
            kwargs["where"] = where
        if limit is not None:
            kwargs["limit"] = limit
        return self._collection.get(**kwargs)

    def search(
        self,
        query_embedding: list[float],
        limit: int = 5,
        where: dict | None = None,
    ) -> dict:
        """
        Query the ChromaDB collection for the nearest neighbors.
        """
        return self._collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=where,
        )

    def get_statistics(self) -> dict:
        """
        Return the database statistics (e.g., number of items).
        """
        return {
            "count": self._collection.count(),
        }
