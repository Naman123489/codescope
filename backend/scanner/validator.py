
from __future__ import annotations

import os
from pathlib import Path


class ProjectValidator:
    """
    Validates a project directory before scanning.
    """

    def validate(self, project_path: Path) -> Path:  #function to check the validity of the project path 
        

        project_path = Path(project_path).resolve()

        self._check_exists(project_path)
        self._check_is_directory(project_path)
        self._check_permissions(project_path)

        return project_path

    def _check_exists(self, path: Path) -> None:  # check wheather  the file exist 
       

        if not path.exists():
            raise FileNotFoundError(
                f"Project directory does not exist: {path}"
            )

    def _check_is_directory(self, path: Path) -> None:   # checks the directory 
       

        if not path.is_dir():
            raise NotADirectoryError(
                f"Expected a directory but received: {path}"
            )

    def _check_permissions(self, path: Path) -> None:    # checks the acess of the path 

        

        if not os.access(path, os.R_OK):
            raise PermissionError(
                f"Cannot read project directory: {path}"
            )