"""
parse_result.py

Defines the immutable data model containing all parsing results for a single file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from backend.models.function_node import FunctionNode
from backend.models.class_node import ClassNode
from backend.models.import_node import ImportNode


@dataclass(slots=True, frozen=True)
class ParseResult:
    file_path: Path
    language: str
    functions: list[FunctionNode]
    classes: list[ClassNode]
    imports: list[ImportNode]
    sha256: str
