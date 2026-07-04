
from __future__ import annotations
from datetime import datetime
from pathlib import Path
from backend.models.scan_result import ScanResult
from backend.scanner.collector import FileCollector
from backend.scanner.detector import LanguageDetector
from backend.scanner.filters import FileFilter
from backend.scanner.hashes import HashGenerator
from backend.scanner.metadata import MetadataGenerator
from backend.scanner.validator import ProjectValidator
class Scanner:


    __slots__ = (
        "_validator",
        "_collector",
        "_filter",
        "_detector",
        "_metadata",
        "_hasher",
    )

    def __init__(self) -> None:

        self._validator = ProjectValidator()
        self._collector = FileCollector()
        self._filter = FileFilter()
        self._detector = LanguageDetector()
        self._metadata = MetadataGenerator()
        self._hasher = HashGenerator()

    def scan(self, project_path: Path | str) -> ScanResult:
      

        project_path = Path(project_path)

        project_path = self._validator.validate(project_path)

        files = self._collector.collect(project_path)

        files = self._filter.filter(files)

        scanned_files = []

        for file in files:

            language = self._detector.detect(file)

            sha256 = self._hasher.generate(file)

            metadata = self._metadata.generate(
                file=file,
                project_root=project_path,
                language=language,
                sha256=sha256,
            )

            scanned_files.append(metadata)

        return ScanResult(
            project_root=project_path,
            scanned_at=datetime.now(),
            total_files=len(scanned_files),
            files=scanned_files,
        )