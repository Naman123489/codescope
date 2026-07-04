"""
detector.py

Provides language detection for source files based on their file extensions.

Responsibilities:
- Detect the programming language of a single source file.
- Detect programming languages for multiple source files.

This module does NOT:
- Parse source code.
- Inspect file contents.
- Validate files.
- Read file metadata.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from types import MappingProxyType

# Immutable mapping of supported file extensions to language names.
_EXTENSION_LANGUAGE_MAP = MappingProxyType({
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "react",
    ".tsx": "react-typescript",
    ".java": "java",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c-header",
    ".hpp": "cpp-header",
    ".cs": "csharp",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".md": "markdown",
})


class LanguageDetector:
    """
    Detects programming languages using file extensions.

    The detector performs extension-based language identification only.
    It does not inspect the contents of a file.
    """

    __slots__ = ()

    def detect(self, file: Path) -> str:
        """
        Detect the programming language of a source file.

        Args:
            file:
                Path to the source file.

        Returns:
            The detected programming language.

        Raises:
            ValueError:
                If the file extension is not supported.
        """

        extension = file.suffix.lower()

        if (language := _EXTENSION_LANGUAGE_MAP.get(extension)) is None:
            raise ValueError(
                f"Unsupported file extension: '{extension}'"
            )

        return language

    def detect_many(self, files: Iterable[Path]) -> list[str]:
        """
        Detect programming languages for multiple source files.

        Args:
            files:
                Collection of source file paths.

        Returns:
            List of detected language names.

        Raises:
            ValueError:
                Propagated if any file has an unsupported extension.
        """

        detect = self.detect

        return [detect(file) for file in files]

    @staticmethod
    def supports(file: Path) -> bool:
        """
        Determine whether the detector supports a file.

        Args:
            file:
                Path to the source file.

        Returns:
            True if the file extension is supported, otherwise False.
        """

        return file.suffix.lower() in _EXTENSION_LANGUAGE_MAP