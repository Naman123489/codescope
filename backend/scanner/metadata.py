"This module is responsible for getting information and data about the files  "


from __future__ import annotations

from pathlib import Path
from datetime import datetime

from backend.models.file_metadata import FileMetadata


class MetadataGenerator:
   

    __slots__ = ()

    def generate(
        self,
        file: Path,
        project_root: Path,
        language: str,\
        sha256: str,
    ) -> FileMetadata:
    

        stat = file.stat()

        return FileMetadata(
            name=file.name,
            extension=file.suffix.lower(),
            language=language,
            absolute_path=file.resolve(),
            relative_path=file.relative_to(project_root),
            parent_directory=file.parent,
            size=stat.st_size,
            created_at=datetime.fromtimestamp(stat.st_ctime),
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            is_hidden=file.name.startswith("."),
            sha256=sha256
        )

