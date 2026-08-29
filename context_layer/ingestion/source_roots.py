from pathlib import Path


class SourceRootDetector:

    IGNORED_DIRECTORIES = {
        ".git",
        ".idea",
        ".gradle",
        ".mvn",
        "target",
        "build",
        "out",
        "node_modules",
        "__pycache__",
    }

    def detect(
        self,
        repository_root: Path,
    ) -> list[Path]:

        roots: list[Path] = []

        conventional_names = {
            "src/main/java",
            "src/test/java",
        }

        for path in repository_root.rglob("*.java"):

            if self.should_ignore(path):
                continue

            relative = path.relative_to(
                repository_root
            )

            parts = relative.parts

            for i in range(
                len(parts)
            ):

                candidate = Path(
                    *parts[:i + 1]
                )

                candidate_str = str(
                    candidate
                ).replace("\\", "/")

                if candidate_str in conventional_names:

                    roots.append(
                        repository_root / candidate
                    )

        roots = self.unique(
            roots
        )

        if roots:
            return roots

        # Fallback for unconventional Java repos.
        # Find directories containing Java files.
        java_dirs = set()

        for path in repository_root.rglob("*.java"):

            if self.should_ignore(path):
                continue

            java_dirs.add(
                path.parent.resolve()
            )

        return sorted(
            java_dirs
        )

    def should_ignore(
        self,
        path: Path,
    ) -> bool:

        return any(
            part in self.IGNORED_DIRECTORIES
            for part in path.parts
        )

    @staticmethod
    def unique(
        paths: list[Path],
    ) -> list[Path]:

        seen = set()
        result = []

        for path in paths:

            resolved = path.resolve()

            if resolved in seen:
                continue

            seen.add(resolved)
            result.append(resolved)

        return result