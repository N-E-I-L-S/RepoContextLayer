from pathlib import Path
from typing import Iterator

from core.models.file import RepositoryFile


class RepositoryScanner:

    DEFAULT_IGNORED_DIRECTORIES = {
        ".git",
        ".idea",
        ".vscode",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".gradle",
        ".mvn",
        "node_modules",
        "target",
        "build",
        "dist",
        "out",
        ".venv",
        "venv",
        "env",
        ".terraform",
        "coverage",
    }

    DEFAULT_IGNORED_FILES = {
        ".DS_Store",
    }

    def __init__(
        self,
        ignored_directories: set[str] | None = None,
        ignored_files: set[str] | None = None,
    ):
        self.ignored_directories = (
            ignored_directories
            if ignored_directories is not None
            else self.DEFAULT_IGNORED_DIRECTORIES
        )

        self.ignored_files = (
            ignored_files
            if ignored_files is not None
            else self.DEFAULT_IGNORED_FILES
        )

    def scan(self, repository_path: str | Path) -> list[RepositoryFile]:
        root = Path(repository_path).resolve()

        if not root.exists():
            raise FileNotFoundError(
                f"Repository path does not exist: {root}"
            )

        if not root.is_dir():
            raise ValueError(
                f"Repository path is not a directory: {root}"
            )

        files = []

        for path in self._walk(root):

            relative_path = path.relative_to(root)

            files.append(
                RepositoryFile(
                    path=str(relative_path),
                    language=None,
                    file_type="unknown",
                    size_bytes=path.stat().st_size,
                )
            )

        return files

    def _walk(self, root: Path) -> Iterator[Path]:

        for path in root.iterdir():

            if path.is_dir():

                if path.name in self.ignored_directories:
                    continue

                yield from self._walk(path)

            elif path.is_file():

                if path.name in self.ignored_files:
                    continue

                yield path