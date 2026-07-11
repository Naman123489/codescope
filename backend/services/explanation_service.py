"""
explanation_service.py

Coordinates file parsing and LLM-based explanation/summarization of specific files.
"""

from __future__ import annotations

from pathlib import Path

from backend.parser.parser import Parser
from backend.scanner.hashes import HashGenerator
from backend.llm.llm import LLMClient


class ExplanationService:
    """
    Service responsible for explaining a source file.
    """

    __slots__ = (
        "_parser",
        "_hasher",
        "_llm",
    )

    def __init__(self, llm: LLMClient) -> None:
        self._parser = Parser()
        self._hasher = HashGenerator()
        self._llm = llm

    def explain_file(
        self,
        file_path: Path | str,
        project_path: Path | str | None = None,
    ) -> dict:
        """
        Parse the file, extract AST metadata, and query the LLM for a summary.
        """
        file_path = Path(file_path).resolve()
        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Compute relative path if project_path is supplied
        rel_path_str = str(file_path)
        if project_path is not None:
            project_path = Path(project_path).resolve()
            if project_path in file_path.parents:
                rel_path_str = str(file_path.relative_to(project_path))

        # Generate hash and parse file
        file_hash = self._hasher.generate(file_path)
        parse_result = self._parser.parse_file(file_path, file_hash)

        # Structure functions, classes, imports
        functions = [
            {
                "name": fn.name,
                "decorators": fn.decorators,
                "start_line": fn.start_line,
                "end_line": fn.end_line,
                "is_method": fn.is_method,
            }
            for fn in parse_result.functions
        ]

        classes = [
            {
                "name": cls.name,
                "decorators": cls.decorators,
                "base_classes": cls.base_classes,
                "start_line": cls.start_line,
                "end_line": cls.end_line,
            }
            for cls in parse_result.classes
        ]

        imports = [
            {
                "name": imp.name,
                "source": imp.source,
                "line_number": imp.line_number,
            }
            for imp in parse_result.imports
        ]

        # Extract unique dependencies (imported modules)
        dependencies = list(sorted({imp.name for imp in parse_result.imports}))

        # Read original code for LLM summarization
        with file_path.open("r", encoding="utf-8", errors="ignore") as f:
            source_code = f.read()

        system_prompt = (
            "You are CodeScope AI, a software architecture analyzer.\n"
            "Analyze the provided source file and write a concise, one-paragraph summary explaining its purpose and responsibilities.\n"
            "Be direct, brief, and technical."
        )

        user_prompt = (
            f"File: {rel_path_str}\n"
            f"Functions: {', '.join(fn['name'] for fn in functions) if functions else 'None'}\n"
            f"Classes: {', '.join(cls['name'] for cls in classes) if classes else 'None'}\n\n"
            f"Source Code:\n"
            f"```\n"
            f"{source_code}\n"
            f"```\n"
        )

        summary = self._llm.query(system_prompt, user_prompt, temperature=0.2)

        return {
            "file_name": file_path.name,
            "relative_path": rel_path_str,
            "summary": summary.strip(),
            "functions": functions,
            "classes": classes,
            "imports": imports,
            "dependencies": dependencies,
        }
