"""
chat_service.py

Coordinates semantic search retrieval and LLM answer generation for natural language questions.
"""

from __future__ import annotations

from pathlib import Path

from backend.search.search import Retriever
from backend.llm.llm import LLMClient


class ChatService:
    """
    Orchestrates the retrieve-then-answer pipeline.
    """

    __slots__ = (
        "_retriever",
        "_llm",
    )

    def __init__(self, retriever: Retriever, llm: LLMClient) -> None:
        self._retriever = retriever
        self._llm = llm

    def chat(self, project_path: Path | str, query: str) -> dict:
        """
        Retrieve context chunks, query LLM, and return response with sources.
        """
        project_path = Path(project_path).resolve()

        # Retrieve top 5 relevant code chunks
        search_result = self._retriever.retrieve(
            query=query, limit=5, project_path=project_path
        )

        # Format context for the LLM
        context_blocks = []
        sources = []

        for i, chunk in enumerate(search_result.chunks):
            # Record source information
            source_info = {
                "file_path": str(chunk.file_path.relative_to(project_path))
                if project_path in chunk.file_path.parents
                else str(chunk.file_path),
                "name": chunk.name,
                "chunk_type": chunk.chunk_type,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "score": search_result.scores[i],
            }
            sources.append(source_info)

            # Build code context block
            block = (
                f"Source File: {source_info['file_path']}\n"
                f"Location: Line {chunk.start_line} - {chunk.end_line} ({chunk.chunk_type} '{chunk.name}')\n"
                f"Code:\n"
                f"```\n"
                f"{chunk.source_code}\n"
                f"```\n"
            )
            context_blocks.append(block)

        context_text = (
            "\n---\n".join(context_blocks)
            if context_blocks
            else "No relevant code found."
        )

        system_prompt = (
            "You are CodeScope AI, an advanced codebase intelligence assistant.\n"
            "Answer the user's natural language programming question using only the provided codebase context chunks.\n"
            "Be precise, clear, and refer directly to the functions/classes in the code context.\n"
            "If the provided code context is insufficient, state that clearly."
        )

        user_prompt = (
            f"Context Code Chunks:\n"
            f"{context_text}\n\n"
            f"User Question: {query}\n\n"
            f"Provide a helpful answer:"
        )

        answer = self._llm.query(system_prompt, user_prompt, temperature=0.3)

        return {"answer": answer, "sources": sources}
