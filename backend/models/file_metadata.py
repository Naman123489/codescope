"""
file_metadata.py

Defines the immutable data model representing a scanned source file.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(slots=True, frozen=True)
class FileMetadata:
   
    name: str
    extension: str
    language: str
 

    absolute_path: Path
    relative_path: Path
    parent_directory: Path

 

    size: int

    created_at: datetime
    modified_at: datetime

    is_hidden: bool

  

    sha256: str