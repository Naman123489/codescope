"""
class_node.py

Defines the immutable data model representing a parsed class.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ClassNode:
    name: str
    docstring: str | None
    decorators: list[str]
    base_classes: list[str]
    start_line: int
    end_line: int
    source_code: str
