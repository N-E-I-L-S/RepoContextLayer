import argparse

from ingestion.loader import (
    RepositoryLoader,
)

from core.graph.builder import (
    GraphBuilder,
)


def main():

    parser = argparse.ArgumentParser(
        description="RepoContextLayer - Java repository analyzer"
    )

    parser.add_argument(
        "repository",
        help="Path to Java repository",
    )

    args = parser.parse_args()

    loader = RepositoryLoader(
        args.repository
    )

    context = loader.load()

    graph = GraphBuilder().build(
        context
    )

    print()
    print("=" * 60)
    print("RepoContextLayer")
    print("=" * 60)

    print(
        f"Repository : "
        f"{context.repository.name}"
    )

    print(
        f"Build      : "
        f"{context.repository.build_system}"
    )

    print(
        f"Java       : "
        f"{context.repository.java_version or 'unknown'}"
    )

    print(
        f"Files      : "
        f"{len(context.files)}"
    )

    print(
        f"Symbols    : "
        f"{len(context.symbols)}"
    )

    print(
        f"Relations  : "
        f"{len(context.relationships)}"
    )

    print(
        f"Graph nodes: "
        f"{len(graph.nodes)}"
    )

    print(
        f"Graph edges: "
        f"{len(graph.edges)}"
    )

    print()
    print("SYMBOLS")
    print("-" * 60)

    for symbol in context.symbols:

        print(
            f"{symbol.kind:12} "
            f"{symbol.qualified_name}"
        )

    print()
    print("RELATIONSHIPS")
    print("-" * 60)

    for relationship in context.relationships:

        source = next(
            (
                s
                for s in context.symbols
                if s.id == relationship.source_id
            ),
            None,
        )

        target = next(
            (
                s
                for s in context.symbols
                if s.id == relationship.target_id
            ),
            None,
        )

        source_name = (
            source.qualified_name
            if source
            else relationship.source_id
        )

        target_name = (
            target.qualified_name
            if target
            else relationship.metadata.get(
                "target_name",
                relationship.target_id,
            )
        )

        resolution = (
            relationship.metadata.get(
                "resolution"
            )
        )

        print(
            f"{source_name} "
            f"{relationship.type} "
            f"{target_name}"
            f" [{resolution}]"
            if resolution
            else
            f"{source_name} "
            f"{relationship.type} "
            f"{target_name}"
        )


if __name__ == "__main__":
    main()