from pathlib import Path
import hashlib

from core.models.repository import Repository
from core.models.context import RepositoryContext

from ingestion.repository_detector import (
    RepositoryDetector,
)

from ingestion.source_roots import (
    SourceRootDetector,
)

from ingestion.scanner import (
    RepositoryScanner,
)

from parsers.java.parser import (
    JavaParser,
)

from resolution.symbol_resolver import (
    SymbolResolver,
)

from resolution.java.pipeline import (JavaResolutionPipeline,)

class RepositoryLoader:

    def __init__(
        self,
        repository_path: str | Path,
    ):

        self.root = Path(
            repository_path
        ).resolve()

        if not self.root.exists():
            raise FileNotFoundError(
                f"Repository does not exist: {self.root}"
            )

        if not self.root.is_dir():
            raise ValueError(
                f"Repository path is not a directory: {self.root}"
            )

        self.detector = (
            RepositoryDetector()
        )

        self.source_root_detector = (
            SourceRootDetector()
        )

        self.scanner = (
            RepositoryScanner()
        )

        self.java_parser = (
            JavaParser()
        )

        self.resolver = (
            SymbolResolver()
        )

    def load(
        self,
    ) -> RepositoryContext:

        build_system = (
            self.detector.detect_build_system(
                self.root
            )
        )

        java_version = (
            self.detector.detect_java_version(
                self.root,
                build_system,
            )
        )

        source_roots = (
            self.source_root_detector.detect(
                self.root
            )
        )

        repository_id = hashlib.sha1(
            str(self.root).encode()
        ).hexdigest()

        repository = Repository(
            id=repository_id,
            name=self.root.name,
            root_path=str(
                self.root
            ),
            build_system=build_system,
            java_version=java_version,
            source_roots=[
                str(root)
                for root in source_roots
            ],
        )

        context = RepositoryContext(
            repository=repository
        )

        files = (
            self.scanner.scan_java_files(
                self.root
            )
        )

        context.files = [
            str(file)
            for file in files
        ]

        for file in files:

            source = file.read_bytes()

            self.java_parser.parse_file(
                file_path=file,
                source=source,
                context=context,
            )

        # Resolve all cross-file references.
        self.resolution_pipeline.resolve(context)
        return context