"""
collector.py

 collects all files from a project directory.

Responsibilities:
- Return every file found.


"""

from __future__ import annotations

from pathlib import Path


class FileCollector:
    """
    Collects all files from a project directory.
    """

    def collect(self, project_path: Path) -> list[Path]:
        """
        Collect every file inside the project.

        Args:
            project_path: Root project directory.

        Returns:
            List of file paths.
        """

        files: list[Path] = []

        for item in project_path.rglob("*"):

            if item.is_file():
                files.append(item)

        return files