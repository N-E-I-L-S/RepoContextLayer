from pathlib import Path
import re


class RepositoryDetector:

    def detect_build_system(
        self,
        root: Path,
    ) -> str:

        if (root / "pom.xml").exists():
            return "maven"

        if (root / "build.gradle").exists():
            return "gradle"

        if (root / "build.gradle.kts").exists():
            return "gradle"

        return "plain"

    def detect_java_version(
        self,
        root: Path,
        build_system: str,
    ) -> str | None:

        if build_system == "maven":
            return self._detect_maven_java_version(
                root / "pom.xml"
            )

        if build_system == "gradle":

            for name in [
                "build.gradle",
                "build.gradle.kts",
            ]:

                file = root / name

                if file.exists():

                    result = self._detect_gradle_java_version(
                        file
                    )

                    if result:
                        return result

        return None

    def _detect_maven_java_version(
        self,
        pom: Path,
    ) -> str | None:

        if not pom.exists():
            return None

        text = pom.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        patterns = [
            r"<maven\.compiler\.source>\s*([^<]+)",
            r"<maven\.compiler\.target>\s*([^<]+)",
            r"<java\.version>\s*([^<]+)",
            r"<java-version>\s*([^<]+)",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                text,
            )

            if match:
                return match.group(1).strip()

        return None

    def _detect_gradle_java_version(
        self,
        build_file: Path,
    ) -> str | None:

        text = build_file.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        patterns = [
            r"JavaLanguageVersion\.of\(\s*(\d+)\s*\)",
            r"sourceCompatibility\s*=\s*['\"]?(\d+(?:\.\d+)?)",
            r"targetCompatibility\s*=\s*['\"]?(\d+(?:\.\d+)?)",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                text,
            )

            if match:
                return match.group(1)

        return None