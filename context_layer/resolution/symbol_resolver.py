from core.models.context import RepositoryContext
from core.models.relationship import Relationship

from .symbol_index import SymbolIndex


class SymbolResolver:

    def resolve(
        self,
        context: RepositoryContext,
    ) -> None:

        index = SymbolIndex()

        index.add_all(
            context.symbols
        )

        resolved_relationships = []

        for relationship in context.relationships:

            if not relationship.target_id.startswith(
                "unresolved:"
            ):

                resolved_relationships.append(
                    relationship
                )

                continue

            source = index.get_by_id(
                relationship.source_id
            )

            if not source:

                continue

            target = self._resolve_target(
                relationship,
                source,
                index,
                context,
            )

            if target:

                relationship.target_id = target.id

                relationship.metadata[
                    "resolution"
                ] = "resolved"

            resolved_relationships.append(
                relationship
            )

        context.relationships = (
            resolved_relationships
        )

    def _resolve_target(
        self,
        relationship: Relationship,
        source,
        index: SymbolIndex,
        context: RepositoryContext,
    ):

        metadata = (
            relationship.metadata
        )

        target_name = metadata.get(
            "target_name"
        )

        if not target_name:

            method_name = metadata.get(
                "method"
            )

            receiver = metadata.get(
                "receiver"
            )

            if receiver and method_name:

                return self._resolve_method_call(
                    receiver,
                    method_name,
                    source,
                    index,
                )

            return None

        # Exact qualified name
        target = index.get_by_qualified_name(
            target_name
        )

        if target:
            return target

        # Same package / enclosing type
        candidates = index.find_by_name(
            target_name
        )

        if not candidates:
            return None

        # Prefer same package.
        source_package = source.metadata.get(
            "package"
        )

        same_package = [
            candidate
            for candidate in candidates
            if candidate.metadata.get(
                "package"
            ) == source_package
        ]

        if len(same_package) == 1:
            return same_package[0]

        if len(candidates) == 1:
            return candidates[0]

        return None

    def _resolve_method_call(
        self,
        receiver: str,
        method_name: str,
        source,
        index: SymbolIndex,
    ):

        # Case:
        #
        # repository.save()
        #
        # Find a field named repository,
        # determine its type, then find
        # matching method.

        receiver_symbols = index.find_by_name(
            receiver
        )

        for receiver_symbol in receiver_symbols:

            if receiver_symbol.kind != "field":
                continue

            field_type = (
                receiver_symbol.metadata.get(
                    "type"
                )
            )

            if not field_type:
                continue

            methods = index.find_by_name(
                method_name
            )

            matching = []

            for method in methods:

                if method.kind != "method":
                    continue

                if method.parent_id is None:
                    continue

                parent = index.get_by_id(
                    method.parent_id
                )

                if not parent:
                    continue

                if (
                    parent.name
                    == field_type
                ):
                    matching.append(
                        method
                    )

            if len(matching) == 1:
                return matching[0]

        # Fallback:
        # if only one method has this name,
        # use it.
        methods = [
            s
            for s in index.find_by_name(
                method_name
            )
            if s.kind == "method"
        ]

        if len(methods) == 1:
            return methods[0]

        return None