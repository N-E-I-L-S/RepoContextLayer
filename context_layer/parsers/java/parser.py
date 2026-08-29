import re
from pathlib import Path

from tree_sitter import Language, Parser
import tree_sitter_java

from core.parser.base import LanguageParser
from core.models.file import RepositoryFile
from core.models.context import RepositoryContext
from core.models.symbol import Symbol
from core.models.relationship import Relationship
from core.models.location import SourceLocation


class JavaParser(LanguageParser):

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def __init__(self):

        self.java_language = Language(
            tree_sitter_java.language()
        )

        self.parser = Parser(
            self.java_language
        )

    # ============================================================
    # LANGUAGE
    # ============================================================

    @property
    def language(self) -> str:
        return "java"

    # ============================================================
    # PUBLIC PARSE
    # ============================================================

    def parse(
        self,
        file: RepositoryFile,
        context: RepositoryContext,
    ) -> None:

        repository_root = Path(
            context.repository.root_path
        )

        file_path = repository_root / file.path

        if not file_path.exists():
            raise FileNotFoundError(
                f"Java file does not exist: {file_path}"
            )

        with file_path.open(
            "rb"
        ) as source_file:

            code_bytes = source_file.read()

        tree = self.parser.parse(
            code_bytes
        )

        root = tree.root_node

        package_name = self.extract_package(
            root,
            code_bytes,
        )

        imports = self.extract_imports(
            root,
            code_bytes,
        )

        self.process_tree(
            root=root,
            code_bytes=code_bytes,
            file=file,
            context=context,
            package_name=package_name,
            imports=imports,
        )

    # ============================================================
    # TREE PROCESSING
    # ============================================================

    def process_tree(
        self,
        root,
        code_bytes,
        file,
        context,
        package_name,
        imports,
    ):

        # Only process top-level types here.
        #
        # process_type() recursively handles nested classes/interfaces.
        #
        # This prevents the old visitor from processing the same nested
        # class multiple times.

        for child in root.named_children:

            if child.type not in (
                "class_declaration",
                "interface_declaration",
                "enum_declaration",
                "record_declaration",
            ):
                continue

            self.process_type(
                node=child,
                code_bytes=code_bytes,
                file=file,
                context=context,
                package_name=package_name,
                imports=imports,
                enclosing_type=None,
            )

    # ============================================================
    # TYPE PROCESSING
    # ============================================================

    def process_type(
        self,
        node,
        code_bytes,
        file,
        context,
        package_name,
        imports,
        enclosing_type=None,
    ):

        name_node = node.child_by_field_name(
            "name"
        )

        if name_node is None:
            return

        type_name = self.get_text(
            name_node,
            code_bytes,
        )

        # --------------------------------------------------------
        # Qualified name
        # --------------------------------------------------------

        if enclosing_type:

            qualified_name = (
                f"{enclosing_type.qualified_name}"
                f".{type_name}"
            )

        elif package_name:

            qualified_name = (
                f"{package_name}.{type_name}"
            )

        else:

            qualified_name = type_name

        # --------------------------------------------------------
        # Type kind
        # --------------------------------------------------------

        type_kind_map = {
            "class_declaration": "class",
            "interface_declaration": "interface",
            "enum_declaration": "enum",
            "record_declaration": "record",
        }

        class_kind = type_kind_map.get(
            node.type,
            "class",
        )

        # --------------------------------------------------------
        # Metadata
        # --------------------------------------------------------

        annotations = self.extract_direct_annotations(
            node,
            code_bytes,
        )

        layer = self.detect_layer(
            file.path,
            annotations,
        )

        class_location = self.get_location(
            node,
            file.path,
        )

        # --------------------------------------------------------
        # CLASS SYMBOL
        # --------------------------------------------------------

        class_symbol = Symbol(
            id=qualified_name,
            repository_id=context.repository.id,
            name=type_name,
            qualified_name=qualified_name,
            kind=class_kind,
            language="java",
            location=class_location,
            signature=self.get_text(
                node,
                code_bytes,
            ),
            parent_id=(
                enclosing_type.id
                if enclosing_type
                else None
            ),
            metadata={
                "package": package_name,
                "imports": imports,
                "annotations": annotations,
                "layer": layer,
                "file": file.path,
                "extends": self.extract_extends(
                    node,
                    code_bytes,
                ),
                "implements": self.extract_implements(
                    node,
                    code_bytes,
                ),
            },
        )

        self.add_symbol(
            context,
            class_symbol,
        )

        # --------------------------------------------------------
        # Nested type containment
        # --------------------------------------------------------

        if enclosing_type:

            self.add_relationship(
                context,
                Relationship(
                    source_id=enclosing_type.id,
                    target_id=class_symbol.id,
                    type="CONTAINS",
                    metadata={
                        "kind": class_kind,
                    },
                ),
            )

        # --------------------------------------------------------
        # Members
        # --------------------------------------------------------

        fields = []
        methods = []
        constructors = []
        injections = []

        body = node.child_by_field_name(
            "body"
        )

        if body is not None:

            for child in body.named_children:

                # ================================================
                # FIELD
                # ================================================

                if child.type == "field_declaration":

                    self.process_field(
                        child=child,
                        code_bytes=code_bytes,
                        file=file,
                        context=context,
                        class_symbol=class_symbol,
                        fields=fields,
                        injections=injections,
                    )

                # ================================================
                # CONSTRUCTOR
                # ================================================

                elif child.type == "constructor_declaration":

                    constructor = (
                        self.process_constructor(
                            child=child,
                            code_bytes=code_bytes,
                            file=file,
                            context=context,
                            class_symbol=class_symbol,
                            injections=injections,
                        )
                    )

                    if constructor:
                        constructors.append(
                            constructor.id
                        )

                # ================================================
                # METHOD
                # ================================================

                elif child.type in (
                    "method_declaration",
                ):

                    method = (
                        self.process_method(
                            child=child,
                            code_bytes=code_bytes,
                            file=file,
                            context=context,
                            class_symbol=class_symbol,
                        )
                    )

                    if method:
                        methods.append(
                            method.id
                        )

                # ================================================
                # NESTED TYPES
                # ================================================

                elif child.type in (
                    "class_declaration",
                    "interface_declaration",
                    "enum_declaration",
                    "record_declaration",
                ):

                    self.process_type(
                        node=child,
                        code_bytes=code_bytes,
                        file=file,
                        context=context,
                        package_name=package_name,
                        imports=imports,
                        enclosing_type=class_symbol,
                    )

        # --------------------------------------------------------
        # Class metadata
        # --------------------------------------------------------

        class_symbol.metadata.update(
            {
                "fields": fields,
                "methods": methods,
                "constructors": constructors,
                "injections": injections,
            }
        )

        # --------------------------------------------------------
        # Spring repository metadata
        # --------------------------------------------------------

        if layer == "repository":

            model = self.extract_repository_model(
                node,
                code_bytes,
            )

            class_symbol.metadata.update(
                {
                    "repository": True,
                    "repository_model": model,
                    "framework": "spring",
                }
            )

        # --------------------------------------------------------
        # Entity metadata
        # --------------------------------------------------------

        if layer == "model":

            class_symbol.metadata.update(
                {
                    "entity": True,
                    "framework": "spring",
                }
            )

    # ============================================================
    # FIELD PROCESSING
    # ============================================================

    def process_field(
        self,
        child,
        code_bytes,
        file,
        context,
        class_symbol,
        fields,
        injections,
    ):

        type_node = child.child_by_field_name(
            "type"
        )

        field_type = (
            self.get_text(
                type_node,
                code_bytes,
            )
            if type_node is not None
            else "unknown"
        )

        field_annotations = (
            self.extract_direct_annotations(
                child,
                code_bytes,
            )
        )

        declarators = [
            node
            for node in child.named_children
            if node.type == "variable_declarator"
        ]

        for variable in declarators:

            name_node = variable.child_by_field_name(
                "name"
            )

            if name_node is None:
                continue

            field_name = self.get_text(
                name_node,
                code_bytes,
            )

            field_id = (
                f"{class_symbol.qualified_name}"
                f".{field_name}"
            )

            field_symbol = Symbol(
                id=field_id,
                repository_id=context.repository.id,
                name=field_name,
                qualified_name=field_id,
                kind="field",
                language="java",
                location=self.get_location(
                    variable,
                    file.path,
                ),
                signature=(
                    f"{field_type} {field_name}"
                ),
                parent_id=class_symbol.id,
                metadata={
                    "type": field_type,
                    "annotations": field_annotations,
                    "file": file.path,
                    "package": class_symbol.metadata.get(
                        "package"
                    ),
                },
            )

            self.add_symbol(
                context,
                field_symbol,
            )

            self.add_relationship(
                context,
                Relationship(
                    source_id=class_symbol.id,
                    target_id=field_id,
                    type="CONTAINS",
                    metadata={
                        "kind": "field",
                    },
                ),
            )

            fields.append(
                {
                    "name": field_name,
                    "type": field_type,
                    "annotations": field_annotations,
                }
            )

            # ----------------------------------------------------
            # Dependency injection
            # ----------------------------------------------------

            if self.is_injection_annotation(
                field_annotations
            ):

                injections.append(
                    {
                        "field": field_name,
                        "type": field_type,
                        "annotations": field_annotations,
                        "mechanism": "field",
                    }
                )

                self.add_relationship(
                    context,
                    Relationship(
                        source_id=class_symbol.id,
                        target_id=field_id,
                        type="INJECTS",
                        metadata={
                            "injection": "field",
                            "framework": "spring"
                            if "Autowired"
                            in field_annotations
                            else "java",
                            "type": field_type,
                        },
                    ),
                )

    # ============================================================
    # CONSTRUCTOR PROCESSING
    # ============================================================

    def process_constructor(
        self,
        child,
        code_bytes,
        file,
        context,
        class_symbol,
        injections,
    ):

        name_node = child.child_by_field_name(
            "name"
        )

        if name_node is None:
            return None

        constructor_name = self.get_text(
            name_node,
            code_bytes,
        )

        parameters = []

        param_node = child.child_by_field_name(
            "parameters"
        )

        if param_node is not None:

            for parameter in param_node.named_children:

                if parameter.type not in (
                    "formal_parameter",
                    "spread_parameter",
                ):
                    continue

                type_node = parameter.child_by_field_name(
                    "type"
                )

                name_node = parameter.child_by_field_name(
                    "name"
                )

                if (
                    type_node is None
                    or name_node is None
                ):
                    continue

                parameter_type = self.get_text(
                    type_node,
                    code_bytes,
                )

                parameter_name = self.get_text(
                    name_node,
                    code_bytes,
                )

                parameters.append(
                    {
                        "name": parameter_name,
                        "type": parameter_type,
                    }
                )

        constructor_id = (
            f"{class_symbol.qualified_name}"
            f".{constructor_name}"
        )

        constructor_symbol = Symbol(
            id=constructor_id,
            repository_id=context.repository.id,
            name=constructor_name,
            qualified_name=constructor_id,
            kind="constructor",
            language="java",
            location=self.get_location(
                child,
                file.path,
            ),
            signature=self.get_text(
                child,
                code_bytes,
            ),
            parent_id=class_symbol.id,
            metadata={
                "parameters": parameters,
                "annotations": (
                    self.extract_direct_annotations(
                        child,
                        code_bytes,
                    )
                ),
                "file": file.path,
                "package": class_symbol.metadata.get(
                    "package"
                ),
            },
        )

        self.add_symbol(
            context,
            constructor_symbol,
        )

        self.add_relationship(
            context,
            Relationship(
                source_id=class_symbol.id,
                target_id=constructor_id,
                type="CONTAINS",
                metadata={
                    "kind": "constructor",
                },
            ),
        )

        # --------------------------------------------------------
        # Constructor injection metadata
        # --------------------------------------------------------

        constructor_annotations = (
            constructor_symbol.metadata.get(
                "annotations",
                [],
            )
        )

        constructor_is_injection = (
            self.is_injection_annotation(
                constructor_annotations
            )
            or bool(parameters)
        )

        if constructor_is_injection:

            for parameter in parameters:

                injections.append(
                    {
                        "parameter": parameter["name"],
                        "type": parameter["type"],
                        "mechanism": "constructor",
                    }
                )

                # The relationship points from the constructor
                # to the TYPE initially. The resolution layer
                # can resolve the type to the actual symbol.

                self.add_relationship(
                    context,
                    Relationship(
                        source_id=constructor_id,
                        target_id=parameter["type"],
                        type="INJECTS",
                        metadata={
                            "parameter": parameter["name"],
                            "mechanism": "constructor",
                            "resolution": "unresolved",
                        },
                    ),
                )

        return constructor_symbol

    # ============================================================
    # METHOD PROCESSING
    # ============================================================

    def process_method(
        self,
        child,
        code_bytes,
        file,
        context,
        class_symbol,
    ):

        name_node = child.child_by_field_name(
            "name"
        )

        if name_node is None:
            return None

        method_name = self.get_text(
            name_node,
            code_bytes,
        )

        return_node = child.child_by_field_name(
            "type"
        )

        return_type = (
            self.get_text(
                return_node,
                code_bytes,
            )
            if return_node is not None
            else "void"
        )

        method_annotations = (
            self.extract_direct_annotations(
                child,
                code_bytes,
            )
        )

        parameters = []
        param_type_map = {}
        local_var_types = {}

        param_node = child.child_by_field_name(
            "parameters"
        )

        if param_node is not None:

            for parameter in param_node.named_children:

                if parameter.type not in (
                    "formal_parameter",
                    "spread_parameter",
                ):
                    continue

                type_node = parameter.child_by_field_name(
                    "type"
                )

                name_node = parameter.child_by_field_name(
                    "name"
                )

                if (
                    type_node is None
                    or name_node is None
                ):
                    continue

                parameter_type = self.get_text(
                    type_node,
                    code_bytes,
                )

                parameter_name = self.get_text(
                    name_node,
                    code_bytes,
                )

                parameters.append(
                    {
                        "name": parameter_name,
                        "type": parameter_type,
                    }
                )

                param_type_map[
                    parameter_name
                ] = parameter_type

        # --------------------------------------------------------
        # Local variable types
        # --------------------------------------------------------

        body = child.child_by_field_name(
            "body"
        )

        if body is not None:

            self.extract_local_variables(
                body=body,
                code_bytes=code_bytes,
                local_var_types=local_var_types,
            )

        # --------------------------------------------------------
        # Method calls
        # --------------------------------------------------------

        calls = []

        if body is not None:

            self.extract_method_calls(
                body=body,
                code_bytes=code_bytes,
                calls=calls,
                local_var_types=local_var_types,
                param_type_map=param_type_map,
            )

        method_id = (
            f"{class_symbol.qualified_name}"
            f".{method_name}"
        )

        # --------------------------------------------------------
        # Avoid collisions from overloaded methods
        # --------------------------------------------------------

        existing = self.find_symbol(
            context,
            method_id,
        )

        if existing is not None:

            signature_suffix = (
                ",".join(
                    p["type"]
                    for p in parameters
                )
            )

            method_id = (
                f"{class_symbol.qualified_name}"
                f".{method_name}"
                f"({signature_suffix})"
            )

        method_symbol = Symbol(
            id=method_id,
            repository_id=context.repository.id,
            name=method_name,
            qualified_name=method_id,
            kind="method",
            language="java",
            location=self.get_location(
                child,
                file.path,
            ),
            signature=self.build_method_signature(
                return_type,
                method_name,
                parameters,
            ),
            parent_id=class_symbol.id,
            metadata={
                "class": class_symbol.name,
                "package": class_symbol.metadata.get(
                    "package"
                ),
                "return_type": return_type,
                "parameters": parameters,
                "annotations": method_annotations,
                "calls": calls,
                "layer": class_symbol.metadata.get(
                    "layer"
                ),
                "file": file.path,
            },
        )

        self.add_symbol(
            context,
            method_symbol,
        )

        # --------------------------------------------------------
        # Class contains method
        # --------------------------------------------------------

        self.add_relationship(
            context,
            Relationship(
                source_id=class_symbol.id,
                target_id=method_id,
                type="CONTAINS",
                metadata={
                    "kind": "method",
                },
            ),
        )

        # --------------------------------------------------------
        # CALL relationships
        # --------------------------------------------------------

        for call in calls:

            target = call.get(
                "target"
            )

            if not target:
                continue

            self.add_relationship(
                context,
                Relationship(
                    source_id=method_id,
                    target_id=target,
                    type="CALLS",
                    metadata={
                        "object": call.get(
                            "object"
                        ),
                        "method": call.get(
                            "method"
                        ),
                        "type": call.get(
                            "type"
                        ),
                        "resolution": call.get(
                            "resolution",
                            "unresolved",
                        ),
                    },
                ),
            )

        # --------------------------------------------------------
        # Field reads / writes
        # --------------------------------------------------------

        self.extract_field_relationships(
            body=body,
            code_bytes=code_bytes,
            context=context,
            method_symbol=method_symbol,
            class_symbol=class_symbol,
        )

        return method_symbol

    # ============================================================
    # LOCAL VARIABLES
    # ============================================================

    def extract_local_variables(
        self,
        body,
        code_bytes,
        local_var_types,
    ):

        def visitor(node):

            if node.type != (
                "local_variable_declaration"
            ):
                return

            type_node = node.child_by_field_name(
                "type"
            )

            if type_node is None:
                return

            variable_type = self.get_text(
                type_node,
                code_bytes,
            )

            for child in node.named_children:

                if child.type != (
                    "variable_declarator"
                ):
                    continue

                name_node = child.child_by_field_name(
                    "name"
                )

                if name_node is None:
                    continue

                name = self.get_text(
                    name_node,
                    code_bytes,
                )

                local_var_types[
                    name
                ] = variable_type

        self.walk(
            body,
            visitor,
        )

    # ============================================================
    # METHOD CALL EXTRACTION
    # ============================================================

    def extract_method_calls(
        self,
        body,
        code_bytes,
        calls,
        local_var_types,
        param_type_map,
    ):

        def visitor(node):

            if node.type != "method_invocation":
                return

            method_node = node.child_by_field_name(
                "name"
            )

            if method_node is None:
                return

            method_name = self.get_text(
                method_node,
                code_bytes,
            )

            object_node = node.child_by_field_name(
                "object"
            )

            # ----------------------------------------------------
            # this.validate()
            # ----------------------------------------------------

            if object_node is None:

                calls.append(
                    {
                        "target": method_name,
                        "method": method_name,
                        "object": None,
                        "type": None,
                        "resolution": "unresolved",
                    }
                )

                return

            object_name = self.get_text(
                object_node,
                code_bytes,
            )

            # ----------------------------------------------------
            # Resolve known local / parameter / field types
            # ----------------------------------------------------

            variable_type = (
                local_var_types.get(
                    object_name
                )
                or param_type_map.get(
                    object_name
                )
            )

            if not variable_type:

                # Don't have field information in this
                # function. The resolver will use the owner
                # class and field index later.
                variable_type = None

            target = (
                f"{variable_type}.{method_name}"
                if variable_type
                else method_name
            )

            calls.append(
                {
                    "target": target,
                    "object": object_name,
                    "type": variable_type,
                    "method": method_name,
                    "resolution": (
                        "type_inferred"
                        if variable_type
                        else "unresolved"
                    ),
                }
            )

        self.walk(
            body,
            visitor,
        )

    # ============================================================
    # FIELD READ / WRITE RELATIONSHIPS
    # ============================================================

    def extract_field_relationships(
        self,
        body,
        code_bytes,
        context,
        method_symbol,
        class_symbol,
    ):

        if body is None:
            return

        field_names = {}

        for symbol in context.symbols:

            if symbol.kind != "field":
                continue

            if symbol.parent_id != class_symbol.id:
                continue

            field_names[
                symbol.name
            ] = symbol

        if not field_names:
            return

        # --------------------------------------------------------
        # Track assignments separately.
        # --------------------------------------------------------

        written_fields = set()

        def assignment_visitor(node):

            if node.type != "assignment_expression":
                return

            left = node.child_by_field_name(
                "left"
            )

            if left is None:
                return

            if left.type != "identifier":
                return

            field_name = self.get_text(
                left,
                code_bytes,
            )

            if field_name in field_names:

                written_fields.add(
                    field_name
                )

                field_symbol = field_names[
                    field_name
                ]

                self.add_relationship(
                    context,
                    Relationship(
                        source_id=method_symbol.id,
                        target_id=field_symbol.id,
                        type="WRITES",
                        metadata={},
                    ),
                )

        self.walk(
            body,
            assignment_visitor,
        )

        # --------------------------------------------------------
        # Read detection
        #
        # Don't count identifiers on the LHS of assignments.
        # --------------------------------------------------------

        def identifier_visitor(node):

            if node.type != "identifier":
                return

            name = self.get_text(
                node,
                code_bytes,
            )

            field_symbol = field_names.get(
                name
            )

            if field_symbol is None:
                return

            parent = node.parent

            # LHS of assignment is a write, not a read.
            if (
                parent is not None
                and parent.type
                == "assignment_expression"
                and parent.child_by_field_name(
                    "left"
                ) == node
            ):
                return

            # Don't count declaration itself.
            if (
                parent is not None
                and parent.type
                == "variable_declarator"
                and parent.child_by_field_name(
                    "name"
                ) == node
            ):
                return

            self.add_relationship(
                context,
                Relationship(
                    source_id=method_symbol.id,
                    target_id=field_symbol.id,
                    type="READS",
                    metadata={},
                ),
            )

        self.walk(
            body,
            identifier_visitor,
        )

    # ============================================================
    # IMPORTS
    # ============================================================

    def extract_imports(
        self,
        root,
        code_bytes,
    ) -> dict[str, str]:

        imports = {}

        def visitor(node):

            if node.type != "import_declaration":
                return

            text = self.get_text(
                node,
                code_bytes,
            ).strip()

            text = text.rstrip(";")

            text = re.sub(
                r"^import\s+",
                "",
                text,
            )

            text = text.strip()

            # static import
            if text.startswith(
                "static "
            ):
                text = text[len("static "):].strip()

            if text.endswith(".*"):

                package = text[:-2]

                imports[
                    f"*:{package}"
                ] = text

                return

            simple_name = (
                text.split(".")[-1]
            )

            imports[
                simple_name
            ] = text

        self.walk(
            root,
            visitor,
        )

        return imports

    # ============================================================
    # PACKAGE
    # ============================================================

    def extract_package(
        self,
        root,
        code_bytes,
    ) -> str | None:

        package_name = None

        for child in root.named_children:

            if child.type != "package_declaration":
                continue

            text = self.get_text(
                child,
                code_bytes,
            )

            text = re.sub(
                r"^package\s+",
                "",
                text.strip(),
            )

            package_name = (
                text.rstrip(";").strip()
            )

            break

        return package_name

    # ============================================================
    # EXTENDS
    # ============================================================

    def extract_extends(
        self,
        node,
        code_bytes,
    ):

        superclass = node.child_by_field_name(
            "superclass"
        )

        if superclass is None:
            return None

        return self.get_text(
            superclass,
            code_bytes,
        )

    # ============================================================
    # IMPLEMENTS
    # ============================================================

    def extract_implements(
        self,
        node,
        code_bytes,
    ):

        interfaces = []

        for child in node.named_children:

            if child.type not in (
                "super_interfaces",
            ):
                continue

            for interface in child.named_children:

                text = self.get_text(
                    interface,
                    code_bytes,
                )

                if text:
                    interfaces.append(
                        text
                    )

        return self.unique(
            interfaces
        )

    # ============================================================
    # SPRING / LAYER DETECTION
    # ============================================================

    def detect_layer(
        self,
        file_path: str,
        annotations: list[str],
    ) -> str:

        normalized_path = (
            str(file_path)
            .replace("\\", "/")
            .lower()
        )

        path_parts = normalized_path.split(
            "/"
        )

        # --------------------------------------------------------
        # Path based
        # --------------------------------------------------------

        for part in path_parts:

            if part in {
                "controller",
                "controllers",
            }:
                return "controller"

            if part in {
                "service",
                "services",
            }:
                return "service"

            if part in {
                "repository",
                "repositories",
                "dao",
            }:
                return "repository"

            if part in {
                "model",
                "models",
                "entity",
                "entities",
                "domain",
            }:
                return "model"

        # --------------------------------------------------------
        # Annotation based
        # --------------------------------------------------------

        if "RestController" in annotations:
            return "controller"

        if "Controller" in annotations:
            return "controller"

        if "Service" in annotations:
            return "service"

        if "Repository" in annotations:
            return "repository"

        if (
            "Entity" in annotations
            or "Document" in annotations
        ):
            return "model"

        return "main"

    # ============================================================
    # SPRING REPOSITORY MODEL
    # ============================================================

    def extract_repository_model(
        self,
        node,
        code_bytes,
    ):

        text = self.get_text(
            node,
            code_bytes,
        )

        patterns = [
            r"(?:JpaRepository|CrudRepository|"
            r"PagingAndSortingRepository|"
            r"MongoRepository|"
            r"ReactiveMongoRepository)"
            r"\s*<\s*([A-Za-z0-9_.$]+)\s*,",

            r"(?:Repository)"
            r"\s*<\s*([A-Za-z0-9_.$]+)\s*,",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                text,
            )

            if match:
                return match.group(1)

        return None

    # ============================================================
    # ANNOTATIONS
    # ============================================================

    def extract_direct_annotations(
        self,
        node,
        code_bytes,
    ) -> list[str]:

        annotations = []

        for child in node.children:

            # Tree-sitter Java commonly represents:
            #
            # @Service
            #
            # as marker_annotation
            #
            # and:
            #
            # @Autowired(...)
            #
            # as annotation

            if child.type not in (
                "annotation",
                "marker_annotation",
            ):
                continue

            text = self.get_text(
                child,
                code_bytes,
            ).strip()

            # Remove @
            text = text.lstrip("@").strip()

            # Remove annotation arguments:
            #
            # @RequestMapping("/orders")
            #
            # becomes:
            #
            # RequestMapping
            if "(" in text:
                text = text.split(
                    "(",
                    1,
                )[0].strip()

            # Handle qualified annotations:
            #
            # @org.springframework.stereotype.Service
            #
            # -> Service
            if "." in text:
                text = text.split(
                    "."
                )[-1]

            if text:
                annotations.append(
                    text
                )

        return self.unique(
            annotations
        )
    # ============================================================
    # DEPENDENCY INJECTION
    # ============================================================

    @staticmethod
    def is_injection_annotation(
        annotations,
    ) -> bool:

        return bool(
            set(annotations).intersection(
                {
                    "Autowired",
                    "Inject",
                    "Resource",
                }
            )
        )

    # ============================================================
    # SIGNATURE
    # ============================================================

    @staticmethod
    def build_method_signature(
        return_type,
        method_name,
        parameters,
    ) -> str:

        parameter_text = ", ".join(
            parameter["type"]
            for parameter in parameters
        )

        return (
            f"{return_type} "
            f"{method_name}"
            f"({parameter_text})"
        )

    # ============================================================
    # SYMBOL HELPERS
    # ============================================================

    @staticmethod
    def add_symbol(
        context,
        symbol,
    ):

        # Prevent duplicate symbols.
        for existing in context.symbols:

            if existing.id == symbol.id:
                return

        context.symbols.append(symbol)

    @staticmethod
    def find_symbol(
        context,
        symbol_id,
    ):

        for symbol in context.symbols:

            if symbol.id == symbol_id:
                return symbol

        return None

    @staticmethod
    def add_relationship(
        context,
        relationship,
    ):

        # Avoid duplicate relationships.
        for existing in context.relationships:

            if (
                existing.source_id
                == relationship.source_id
                and existing.target_id
                == relationship.target_id
                and existing.type
                == relationship.type
            ):
                return

        context.relationships.append(
            relationship
        )

    # ============================================================
    # LOCATION
    # ============================================================

    def get_location(
        self,
        node,
        file_path,
    ) -> SourceLocation:

        return SourceLocation(
            file=file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            start_column=node.start_point[1],
            end_column=node.end_point[1],
        )

    # ============================================================
    # TEXT
    # ============================================================

    def get_text(
        self,
        node,
        code_bytes,
    ) -> str:

        return code_bytes[
            node.start_byte:node.end_byte
        ].decode(
            "utf-8",
            errors="replace",
        )

    # ============================================================
    # TREE WALK
    # ============================================================

    def walk(
        self,
        node,
        callback,
    ):

        callback(node)

        for child in node.named_children:

            self.walk(
                child,
                callback,
            )

    # ============================================================
    # UNIQUE
    # ============================================================

    @staticmethod
    def unique(
        items,
    ) -> list:

        return list(
            dict.fromkeys(
                items
            )
        )