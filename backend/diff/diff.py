"""
diff.py

Generates suggestions for edits to files based on natural language instructions,
returning a unified diff without modifying the source files.
"""

from __future__ import annotations

import difflib
from pathlib import Path

from backend.llm.llm import LLMClient


class DiffGenerator:
    """
    Generates unified diff suggestions using an LLM.
    """

    __slots__ = ()

    def generate_diff(
        self,
        file_path: Path | str,
        instruction: str,
        llm: LLMClient,
    ) -> str:
        """
        Ask the LLM for suggestions, then generate a unified diff.
        """
        file_path = Path(file_path).resolve()

        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        with file_path.open("r", encoding="utf-8", errors="ignore") as f:
            original_content = f.read()

        # Ask the LLM to perform the edits and return the FULL updated file
        system_prompt = (
            "You are an expert programming assistant that applies file modifications.\n"
            "Your task is to rewrite the file code based on the user's instructions.\n"
            "Return the COMPLETE updated source code for the file.\n"
            "Do not include any explanations, introduction, markdown headers, or comments.\n"
            "Provide ONLY the code. Do not wrap it in markdown code blocks like ```python."
        )

        user_prompt = (
            f"File Path: {file_path.name}\n"
            f"Instruction: {instruction}\n\n"
            f"Original Content:\n"
            f"--- START OF FILE ---\n"
            f"{original_content}\n"
            f"--- END OF FILE ---"
        )

        response = llm.query(system_prompt, user_prompt, temperature=0.1)

        # Post-process to strip markdown code blocks if the LLM outputted them
        modified_content = response.strip()
        if modified_content.startswith("```"):
            # Find the index of the first newline after ```
            first_newline = modified_content.find("\n")
            if first_newline != -1:
                modified_content = modified_content[first_newline + 1 :]
            # Remove trailing ```
            if modified_content.endswith("```"):
                modified_content = modified_content[:-3]
            modified_content = modified_content.strip()

        # Generate unified diff
        original_lines = original_content.splitlines()
        modified_lines = modified_content.splitlines()

        diff = list(
            difflib.unified_diff(
                original_lines,
                modified_lines,
                fromfile=str(file_path.relative_to(file_path.parent.parent)),
                tofile=str(
                    file_path.relative_to(file_path.parent.parent)
                )
                + " (suggested)",
                lineterm="",
            )
        )

        if not diff:
            return "No changes suggested."

        return "\n".join(diff)
