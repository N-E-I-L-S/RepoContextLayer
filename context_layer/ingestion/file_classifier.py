from pathlib import Path


class FileClassifier:

    DOCUMENTATION_EXTENSIONS = {
        ".md",
        ".mdx",
        ".txt",
        ".rst",
    }

    CONFIGURATION_EXTENSIONS = {
        ".yml",
        ".yaml",
        ".json",
        ".xml",
        ".toml",
        ".properties",
        ".conf",
        ".ini",
    }

    TEST_PATTERNS = {
        "test",
        "tests",
        "__tests__",
    }

    BINARY_EXTENSIONS = {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".jar",
        ".class",
        ".exe",
        ".dll",
        ".so",
    }

    def classify(
        self,
        file_path: str,
        language: str | None = None,
    ) -> str:

        path = Path(file_path)

        parts = {part.lower() for part in path.parts}

        # Binary
        if path.suffix.lower() in self.BINARY_EXTENSIONS:
            return "binary"

        # Tests
        if parts.intersection(self.TEST_PATTERNS):
            return "test"

        filename_lower = path.name.lower()

        if (
            filename_lower.startswith("test_")
            or filename_lower.endswith("_test.py")
            or filename_lower.endswith("test.java")
            or filename_lower.endswith("test.scala")
            or "spec" in filename_lower
        ):
            return "test"

        # Documentation
        if path.suffix.lower() in self.DOCUMENTATION_EXTENSIONS:
            return "documentation"

        # Configuration
        if path.suffix.lower() in self.CONFIGURATION_EXTENSIONS:
            return "configuration"

        if path.name in {
            "Dockerfile",
            "Makefile",
        }:
            return "configuration"

        # Source
        if language in {
            "java",
            "python",
            "scala",
        }:
            return "source"

        return "unknown"