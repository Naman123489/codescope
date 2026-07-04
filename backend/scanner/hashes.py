"""
hashes.py

Generates SHA-256 hashes for source files.

Responsibilities:
- Generate SHA-256 hash for a single file.
- Generate SHA-256 hashes for multiple files.

This module does NOT:
- Read metadata.
- Detect programming language.
- Parse source code.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path


class HashGenerator:
    """
    Generates SHA-256 hashes for source files.
    """

    __slots__ = ()

    # 8 KB buffer size.
    # Large enough for efficiency while keeping memory usage low.
    BUFFER_SIZE = 8192

    def generate(self, file: Path) -> str:
        """
        Generate the SHA-256 hash of a file.

        Args:
            file:
                Source file.

        Returns:
            SHA-256 hexadecimal digest.

        Raises:
            OSError:
                If the file cannot be read.
        """

        sha256 = hashlib.sha256()

        with file.open("rb") as stream:

            while chunk := stream.read(self.BUFFER_SIZE):
                sha256.update(chunk)

        return sha256.hexdigest()

    def generate_many(self, files: Iterable[Path]) -> list[str]:
        """
        Generate SHA-256 hashes for multiple files.

        Args:
            files:
                Collection of source files.

        Returns:
            List of SHA-256 hashes.
        """

        generate = self.generate

        return [generate(file) for file in files]