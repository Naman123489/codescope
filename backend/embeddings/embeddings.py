"""
embeddings.py

Generates vector embeddings for code chunks using Sentence Transformers.
Follows the pattern: Embedding Generator -> EmbeddingResult.
"""

from __future__ import annotations

from sentence_transformers import SentenceTransformer

from backend.config.config import EMBEDDING_MODEL_NAME
from backend.models.chunk import Chunk
from backend.models.embedding_result import EmbeddingResult


class EmbeddingGenerator:
    """
    Generates vector embeddings for a list of chunks using Sentence Transformers.
    """

    __slots__ = ("_model",)

    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME) -> None:
        self._model = SentenceTransformer(model_name)

    def generate(self, chunks: list[Chunk]) -> EmbeddingResult:
        """
        Generate embeddings for each chunk's source code.
        """
        if not chunks:
            return EmbeddingResult(chunks=[], embeddings=[])

        # Prepare texts to embed
        texts = [chunk.source_code for chunk in chunks]

        # Generate embeddings as lists of floats
        embeddings_raw = self._model.encode(texts)
        embeddings = [list(map(float, emb)) for emb in embeddings_raw]

        return EmbeddingResult(chunks=chunks, embeddings=embeddings)

    def generate_query(self, query: str) -> list[float]:
        """
        Generate embedding for a single text query.
        """
        embedding_raw = self._model.encode([query])[0]
        return list(map(float, embedding_raw))
