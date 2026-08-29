from resolution.symbol_index import (
    SymbolIndex,
)

from resolution.java.imports import (
    JavaImportResolver,
)

from resolution.java.types import (
    JavaTypeResolver,
)

from resolution.java.di import (
    JavaDependencyResolver,
)

from resolution.java.calls import (
    JavaCallResolver,
)

from resolution.java.spring import (
    JavaSpringAnalyzer,
)


class JavaResolutionPipeline:

    def __init__(self):

        self.imports = (
            JavaImportResolver()
        )

    def resolve(
        self,
        context,
    ):

        # =====================================================
        # PASS 1
        # Build all indexes
        # =====================================================

        index = SymbolIndex()

        index.build(
            context.symbols
        )

        # =====================================================
        # PASS 2
        # Extract imports
        #
        # Replaces imports.json
        # =====================================================

        self.imports.build(
            context
        )

        # =====================================================
        # PASS 3
        # Resolve types
        #
        # Replaces resolved-types.json
        # =====================================================

        type_resolver = (
            JavaTypeResolver(
                index=index,
                imports=self.imports,
            )
        )

        type_resolver.resolve_all(
            context
        )

        # =====================================================
        # PASS 4
        # Dependency injection
        #
        # Replaces di-map.json
        # =====================================================

        dependency_resolver = (
            JavaDependencyResolver(
                index=index,
                type_resolver=type_resolver,
            )
        )

        dependency_resolver.resolve(
            context
        )

        # =====================================================
        # PASS 5
        # Method calls
        # =====================================================

        call_resolver = (
            JavaCallResolver(
                index=index,
                type_resolver=type_resolver,
            )
        )

        call_resolver.resolve(
            context
        )

        # =====================================================
        # PASS 6
        # Spring
        # =====================================================

        spring_analyzer = (
            JavaSpringAnalyzer()
        )

        spring_analyzer.analyze(
            context=context,
            index=index,
        )

        return context