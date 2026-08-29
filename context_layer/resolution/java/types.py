import re

from core.models.relationship import Relationship


JAVA_LANG_TYPES = {
    "String",
    "Object",
    "Integer",
    "Long",
    "Double",
    "Float",
    "Boolean",
    "Byte",
    "Short",
    "Character",
    "Number",
    "Exception",
    "RuntimeException",
    "Throwable",
    "Enum",
    "Iterable",
    "Comparable",
    "StringBuilder",
    "StringBuffer",
}


class JavaTypeResolver:

    def __init__(
        self,
        index,
        imports,
    ):

        self.index = index
        self.imports = imports

        self.resolved: dict[
            str,
            str
        ] = {}

    def resolve_all(
        self,
        context,
    ):

        for symbol in context.symbols:

            if symbol.kind != "field":
                continue

            field_type = symbol.metadata.get(
                "type"
            )

            if not field_type:
                field_type = symbol.signature

            if not field_type:
                continue

            owner = self.index.get(
                symbol.parent_id
            )

            if not owner:
                continue

            resolved = self.resolve(
                owner,
                field_type,
                symbol.location.file,
            )

            if not resolved:
                continue

            self.resolved[
                symbol.qualified_name
            ] = resolved.qualified_name

            context.add_relationship(
                Relationship(
                    source_id=symbol.id,
                    target_id=resolved.id,
                    type="TYPE_OF",
                    metadata={
                        "declared_type": field_type,
                        "resolved_type": resolved.qualified_name,
                    },
                )
            )

    def resolve(
        self,
        owner,
        type_name: str,
        file_path: str,
    ):

        normalized = self._normalize(
            type_name
        )

        if not normalized:
            return None

        # -----------------------------------------------------
        # Exact fully qualified name
        # -----------------------------------------------------

        exact = self.index.find_type(
            normalized
        )

        if exact:
            return exact

        # -----------------------------------------------------
        # Already a simple project type
        # -----------------------------------------------------

        candidates = (
            self.index.by_simple_name(
                normalized
            )
        )

        type_candidates = [
            candidate
            for candidate in candidates
            if candidate.kind
            in {
                "class",
                "interface",
                "enum",
                "record",
            }
        ]

        if len(type_candidates) == 1:
            return type_candidates[0]

        # -----------------------------------------------------
        # Explicit import
        # -----------------------------------------------------

        imported = self.imports.resolve(
            file_path,
            normalized,
        )

        if imported:

            target = self.index.find_type(
                imported
            )

            if target:
                return target

        # -----------------------------------------------------
        # Same package
        # -----------------------------------------------------

        owner_package = (
            owner.metadata.get(
                "package"
            )
        )

        if owner_package:

            same_package = (
                f"{owner_package}.{normalized}"
            )

            target = self.index.find_type(
                same_package
            )

            if target:
                return target

        # -----------------------------------------------------
        # Wildcard imports
        # -----------------------------------------------------

        for package in (
            self.imports.wildcard_packages(
                file_path
            )
        ):

            candidate = (
                f"{package}.{normalized}"
            )

            target = self.index.find_type(
                candidate
            )

            if target:
                return target

        # -----------------------------------------------------
        # Nested / qualified simple name
        # -----------------------------------------------------

        for candidate in (
            self.index.by_qualified_name.values()
        ):

            if candidate.kind not in {
                "class",
                "interface",
                "enum",
                "record",
            }:
                continue

            if candidate.qualified_name.endswith(
                "." + normalized
            ):
                return candidate

        return None

    @staticmethod
    def _normalize(
        type_name: str,
    ) -> str:

        value = type_name.strip()

        # Remove annotations
        value = re.sub(
            r"@\w+",
            "",
            value
        )

        # Remove generic arguments.
        while "<" in value and ">" in value:

            value = re.sub(
                r"<[^<>]*>",
                "",
                value
            )

        value = value.strip()

        # Remove arrays
        value = value.replace(
            "[]",
            ""
        )

        # Varargs
        value = value.replace(
            "...",
            ""
        )

        # Generic wildcards
        value = re.sub(
            r"^\?\s+extends\s+",
            "",
            value
        )

        value = re.sub(
            r"^\?\s+super\s+",
            "",
            value
        )

        return value.strip()