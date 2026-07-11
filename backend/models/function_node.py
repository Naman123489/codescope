"""
function_node.py

Defines the immutable data model representing a parsed function or method.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class FunctionNode:
    name: str
    docstring: str | None
    decorators: list[str]
    start_line: int
    end_line: int
    source_code: str
    is_method: bool
