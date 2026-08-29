from collections import defaultdict

from core.models.symbol import Symbol


class SymbolIndex:

    def __init__(self):
        self.by_id: dict[str, Symbol] = {}

        self.by_name: dict[str, list[Symbol]] = defaultdict(list)

        self.by_qualified_name: dict[str, Symbol] = {}

        self.classes: dict[str, Symbol] = {}

        self.interfaces: dict[str, Symbol] = {}

        self.fields_by_class: dict[
            str,
            dict[str, Symbol]
        ] = defaultdict(dict)

        self.methods_by_class: dict[
            str,
            list[Symbol]
        ] = defaultdict(list)

        self.methods_by_name: dict[
            str,
            list[Symbol]
        ] = defaultdict(list)

        self.constructors_by_class: dict[
            str,
            list[Symbol]
        ] = defaultdict(list)

    # ---------------------------------------------------------
    # Build
    # ---------------------------------------------------------

    def build(
        self,
        symbols: list[Symbol],
    ):

        for symbol in symbols:
            self.add(symbol)

    def add(
        self,
        symbol: Symbol,
    ):

        self.by_id[symbol.id] = symbol

        self.by_name[
            symbol.name
        ].append(symbol)

        self.by_qualified_name[
            symbol.qualified_name
        ] = symbol

        if symbol.kind == "class":
            self.classes[
                symbol.qualified_name
            ] = symbol

        elif symbol.kind == "interface":
            self.interfaces[
                symbol.qualified_name
            ] = symbol

        elif symbol.kind == "field":

            if symbol.parent_id:

                parent = self.by_id.get(
                    symbol.parent_id
                )

                if parent:

                    self.fields_by_class[
                        parent.id
                    ][symbol.name] = symbol

        elif symbol.kind == "method":

            if symbol.parent_id:

                self.methods_by_class[
                    symbol.parent_id
                ].append(symbol)

            self.methods_by_name[
                symbol.name
            ].append(symbol)

        elif symbol.kind == "constructor":

            if symbol.parent_id:

                self.constructors_by_class[
                    symbol.parent_id
                ].append(symbol)

    # ---------------------------------------------------------
    # Lookup
    # ---------------------------------------------------------

    def get(
        self,
        symbol_id: str,
    ) -> Symbol | None:

        return self.by_id.get(
            symbol_id
        )

    def qualified(
        self,
        name: str,
    ) -> Symbol | None:

        return self.by_qualified_name.get(
            name
        )

    def by_simple_name(
        self,
        name: str,
    ) -> list[Symbol]:

        return self.by_name.get(
            name,
            []
        )

    def get_field(
        self,
        class_symbol: Symbol,
        field_name: str,
    ) -> Symbol | None:

        return self.fields_by_class.get(
            class_symbol.id,
            {}
        ).get(
            field_name
        )

    def get_methods(
        self,
        class_symbol: Symbol,
    ) -> list[Symbol]:

        return self.methods_by_class.get(
            class_symbol.id,
            []
        )

    def find_methods(
        self,
        method_name: str,
    ) -> list[Symbol]:

        return self.methods_by_name.get(
            method_name,
            []
        )

    def find_type(
        self,
        qualified_name: str,
    ) -> Symbol | None:

        return (
            self.classes.get(
                qualified_name
            )
            or self.interfaces.get(
                qualified_name
            )
        )