"""
filters.py

Filters collected project files before they enter the scanning pipeline.
"""

from __future__ import annotations

from pathlib import Path


class FileFilter:
    """Filters project files based on predefined rules."""

    __slots__ = ()

    IGNORED_DIRECTORIES: frozenset[str] = frozenset({
        ".git",
        "node_modules",
        "venv",
        "__pycache__",
        ".idea",
        ".vscode",
        "build",
        "dist",
    })

    SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({
        ".py", ".js", ".ts", ".jsx", ".tsx",
        ".java", ".c", ".cpp", ".h", ".hpp",
        ".cs", ".go", ".rs", ".php",
        ".html", ".css", ".json",
        ".yaml", ".yml", ".toml", ".md",
    })

    def filter(self, files: list[Path]) -> list[Path]:
        """
        Filter unwanted project files.

        Args:
            files: List of collected project files.

        Returns:
            Filtered list of files.
        """

        ignored_dirs = self.IGNORED_DIRECTORIES
        supported_exts = self.SUPPORTED_EXTENSIONS

        return [
            file for file in files
            if not self._is_hidden(file)
            and self._is_supported_extension(file, supported_exts)
            and not self._is_ignored_directory(file, ignored_dirs)
        ]

    @staticmethod
    def _is_hidden(file: Path) -> bool:
        """Return True if the file is hidden."""

        return file.name.startswith(".")

    @staticmethod
    def _is_supported_extension(
        file: Path,
        supported_extensions: frozenset[str],
    ) -> bool:
        """Return True if the file extension is supported."""

        return file.suffix.lower() in supported_extensions

    @staticmethod
    def _is_ignored_directory(
        file: Path,
        ignored_directories: frozenset[str],
    ) -> bool:
        """Return True if the file belongs to an ignored directory."""

        return any(
            part in ignored_directories
            for part in file.parts
        )