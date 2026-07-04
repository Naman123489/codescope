"""
scan_result.py

Defines the result returned after scanning a project.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from backend.models.file_metadata import FileMetadata


@dataclass(slots=True, frozen=True)
class ScanResult:       #basic information about the scan result
    
    project_root: Path
    scanned_at: datetime
    total_files: int
    files: list[FileMetadata]