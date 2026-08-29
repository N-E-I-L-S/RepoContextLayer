from core.models.relationship import Relationship


class JavaDependencyResolver:

    DI_ANNOTATIONS = {
        "Autowired",
        "Inject",
        "Resource",
    }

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

        self._resolve_field_injection(
            context
        )

        self._resolve_constructor_injection(
            context
        )

    # ---------------------------------------------------------
    # Field injection
    # ---------------------------------------------------------

    def _resolve_field_injection(
        self,
        context,
    ):

        for symbol in context.symbols:

            if symbol.kind != "field":
                continue

            annotations = set(
                symbol.metadata.get(
                    "annotations",
                    []
                )
            )

            if not annotations.intersection(
                self.DI_ANNOTATIONS
            ):
                continue

            owner = self.index.get(
                symbol.parent_id
            )

            if not owner:
                continue

            field_type = (
                symbol.metadata.get(
                    "type"
                )
                or symbol.signature
            )

            if not field_type:
                continue

            target = self.type_resolver.resolve(
                owner,
                field_type,
                symbol.location.file_path,
            )

            if not target:
                continue

            context.add_relationship(
                Relationship(
                    source_id=owner.id,
                    target_id=target.id,
                    type="INJECTS",
                    metadata={
                        "field": symbol.name,
                        "mechanism": "field",
                        "annotation": self._find_annotation(
                            annotations
                        ),
                    },
                )
            )

    # ---------------------------------------------------------
    # Constructor injection
    # ---------------------------------------------------------

    def _resolve_constructor_injection(
        self,
        context,
    ):

        for constructor in context.symbols:

            if constructor.kind != "constructor":
                continue

            owner = self.index.get(
                constructor.parent_id
            )

            if not owner:
                continue

            parameters = constructor.metadata.get(
                "parameters",
                []
            )

            for parameter in parameters:

                parameter_type = (
                    parameter.get("type")
                )

                if not parameter_type:
                    continue

                target = self.type_resolver.resolve(
                    owner,
                    parameter_type,
                    constructor.location.file,
                )

                if not target:
                    continue

                context.add_relationship(
                    Relationship(
                        source_id=constructor.id,
                        target_id=target.id,
                        type="INJECTS",
                        metadata={
                            "parameter": parameter.get(
                                "name"
                            ),
                            "mechanism": "constructor",
                        },
                    )
                )

    @staticmethod
    def _find_annotation(
        annotations,
    ):

        for annotation in (
            JavaDependencyResolver.DI_ANNOTATIONS
        ):
            if annotation in annotations:
                return annotation

        return None