from core.models.relationship import Relationship


class JavaCallResolver:

    def __init__(
        self,
        index,
        type_resolver,
    ):

        self.index = index
        self.type_resolver = type_resolver

    def resolve(
        self,
        context,
    ):

        for relationship in list(
            context.relationships
        ):

            if relationship.type != "CALLS":
                continue

            if relationship.metadata.get(
                "resolution"
            ) == "resolved":
                continue

            source = self.index.get(
                relationship.source_id
            )

            if not source:
                continue

            target = self._resolve_call(
                relationship,
                source,
            )

            if not target:
                continue

            relationship.target_id = target.id

            relationship.metadata[
                "resolution"
            ] = "resolved"

            relationship.metadata[
                "target"
            ] = target.qualified_name

    def _resolve_call(
        self,
        relationship,
        source,
    ):

        metadata = relationship.metadata

        method_name = metadata.get(
            "method"
        )

        receiver = metadata.get(
            "receiver"
        )

        if not method_name:
            return None

        owner = self.index.get(
            source.parent_id
        )

        if not owner:
            return None

        # -----------------------------------------------------
        # 1. Explicit receiver
        #
        # repository.save()
        # service.createOrder()
        # -----------------------------------------------------

        if receiver:

            field = self.index.get_field(
                owner,
                receiver,
            )

            if field:

                field_type = (
                    field.metadata.get(
                        "type"
                    )
                    or field.signature
                )

                if field_type:

                    target_type = (
                        self.type_resolver.resolve(
                            owner,
                            field_type,
                            source.location.file_path,
                        )
                    )

                    if target_type:

                        method = (
                            self._find_method(
                                target_type,
                                method_name,
                            )
                        )

                        if method:
                            return method

            # -------------------------------------------------
            # Receiver itself could be a class name
            # -------------------------------------------------

            target_type = (
                self.index.find_type(
                    receiver
                )
            )

            if target_type:

                method = (
                    self._find_method(
                        target_type,
                        method_name,
                    )
                )

                if method:
                    return method

            # -------------------------------------------------
            # Simple class name
            # -------------------------------------------------

            candidates = (
                self.index.by_simple_name(
                    receiver
                )
            )

            for candidate in candidates:

                if candidate.kind not in {
                    "class",
                    "interface",
                    "enum",
                    "record",
                }:
                    continue

                method = self._find_method(
                    candidate,
                    method_name,
                )

                if method:
                    return method

        # -----------------------------------------------------
        # 2. Same class call
        #
        # validate()
        # -----------------------------------------------------

        method = self._find_method(
            owner,
            method_name,
        )

        if method:
            return method

        # -----------------------------------------------------
        # 3. Unique global method
        #
        # Last resort only.
        # -----------------------------------------------------

        candidates = (
            self.index.find_methods(
                method_name
            )
        )

        if len(candidates) == 1:
            return candidates[0]

        return None

    def _find_method(
        self,
        class_symbol,
        method_name,
    ):

        candidates = [
            method
            for method in self.index.get_methods(
                class_symbol
            )
            if method.name == method_name
        ]

        if len(candidates) == 1:
            return candidates[0]

        if not candidates:
            return None

        # Until we capture invocation parameter
        # types, don't pretend we can reliably
        # distinguish overloads.
        return candidates[0]