from core.models.relationship import Relationship


class JavaSpringAnalyzer:

    CONTROLLER_ANNOTATIONS = {
        "RestController",
        "Controller",
    }

    SERVICE_ANNOTATIONS = {
        "Service",
    }

    REPOSITORY_ANNOTATIONS = {
        "Repository",
    }

    MODEL_ANNOTATIONS = {
        "Entity",
        "Document",
        "Table",
    }

    BEAN_ANNOTATIONS = {
        "Bean",
    }

    def analyze(
        self,
        context,
        index,
    ):

        self._detect_layers(
            context
        )

        self._resolve_bean_methods(
            context,
            index,
        )

        self._resolve_repository_models(
            context,
            index,
        )

    # ---------------------------------------------------------
    # Layers
    # ---------------------------------------------------------

    def _detect_layers(
        self,
        context,
    ):

        for symbol in context.symbols:

            if symbol.kind not in {
                "class",
                "interface",
            }:
                continue

            annotations = set(
                symbol.metadata.get(
                    "annotations",
                    []
                )
            )

            layer = None

            if annotations.intersection(
                self.CONTROLLER_ANNOTATIONS
            ):
                layer = "controller"

            elif annotations.intersection(
                self.SERVICE_ANNOTATIONS
            ):
                layer = "service"

            elif annotations.intersection(
                self.REPOSITORY_ANNOTATIONS
            ):
                layer = "repository"

            elif annotations.intersection(
                self.MODEL_ANNOTATIONS
            ):
                layer = "model"

            if layer:

                symbol.metadata[
                    "layer"
                ] = layer

    # ---------------------------------------------------------
    # @Bean
    # ---------------------------------------------------------

    def _resolve_bean_methods(
        self,
        context,
        index,
    ):

        for symbol in context.symbols:

            if symbol.kind != "method":
                continue

            annotations = set(
                symbol.metadata.get(
                    "annotations",
                    []
                )
            )

            if not annotations.intersection(
                self.BEAN_ANNOTATIONS
            ):
                continue

            owner = index.get(
                symbol.parent_id
            )

            if not owner:
                continue

            return_type = (
                symbol.metadata.get(
                    "return_type"
                )
            )

            if not return_type:
                continue

            target = self._find_type(
                index,
                return_type,
            )

            if not target:
                continue

            context.add_relationship(
                Relationship(
                    source_id=symbol.id,
                    target_id=target.id,
                    type="PROVIDES",
                    metadata={
                        "mechanism": "@Bean",
                    },
                )
            )

    # ---------------------------------------------------------
    # Spring Data repositories
    # ---------------------------------------------------------

    def _resolve_repository_models(
        self,
        context,
        index,
    ):

        for symbol in context.symbols:

            if symbol.kind != "interface":
                continue

            annotations = set(
                symbol.metadata.get(
                    "annotations",
                    []
                )
            )

            layer = symbol.metadata.get(
                "layer"
            )

            if (
                layer != "repository"
                and not annotations.intersection(
                    self.REPOSITORY_ANNOTATIONS
                )
            ):
                continue

            # We currently rely on parser metadata
            # if it has been extracted.
            repository_model = symbol.metadata.get(
                "repository_model"
            )

            if not repository_model:
                continue

            target = self._find_type(
                index,
                repository_model,
            )

            if not target:
                continue

            context.add_relationship(
                Relationship(
                    source_id=symbol.id,
                    target_id=target.id,
                    type="MANAGES",
                    metadata={
                        "mechanism": "spring-data",
                    },
                )
            )

    @staticmethod
    def _find_type(
        index,
        name,
    ):

        exact = index.find_type(
            name
        )

        if exact:
            return exact

        candidates = (
            index.by_simple_name(
                name
            )
        )

        candidates = [
            candidate
            for candidate in candidates
            if candidate.kind in {
                "class",
                "interface",
                "record",
                "enum",
            }
        ]

        if len(candidates) == 1:
            return candidates[0]

        return None