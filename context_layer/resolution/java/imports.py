from pathlib import Path


class JavaImportResolver:

    def __init__(self):
        self.file_imports: dict[
            str,
            dict[str, str]
        ] = {}

    def build(
        self,
        context,
    ):

        for file_path in context.files:

            path = Path(file_path)

            try:
                source = path.read_text(
                    encoding="utf-8",
                    errors="ignore",
                )
            except OSError:
                continue

            self.file_imports[
                str(path.resolve())
            ] = self._extract(
                source
            )

    def get_imports(
        self,
        file_path: str,
    ) -> dict[str, str]:

        return self.file_imports.get(
            str(
                Path(file_path).resolve()
            ),
            {}
        )

    def resolve(
        self,
        file_path: str,
        simple_name: str,
    ) -> str | None:

        imports = self.get_imports(
            file_path
        )

        return imports.get(
            simple_name
        )

    def _extract(
        self,
        source: str,
    ) -> dict[str, str]:

        result = {}

        for line in source.splitlines():

            line = line.strip()

            if not line.startswith(
                "import "
            ):
                continue

            if line.startswith(
                "import static "
            ):
                continue

            value = (
                line[
                    len("import "):
                ]
                .strip()
                .rstrip(";")
            )

            # Wildcard imports are handled
            # separately by the type resolver.
            if value.endswith(".*"):

                result[
                    "*:" + value[:-2]
                ] = value

                continue

            simple_name = (
                value.split(".")[-1]
            )

            result[
                simple_name
            ] = value

        return result

    def wildcard_packages(
        self,
        file_path: str,
    ) -> list[str]:

        imports = self.get_imports(
            file_path
        )

        return [
            value[:-2]
            for key, value
            in imports.items()
            if key.startswith("*:")
            and value.endswith(".*")
        ]