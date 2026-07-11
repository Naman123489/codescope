"""
import_node.py

Defines the immutable data model representing a parsed import.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ImportNode:
    name: str
    source: str
    line_number: int
