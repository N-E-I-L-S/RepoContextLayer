from pathlib import Path

from core.models.context import RepositoryContext
from core.models.repository import Repository
from core.models.file import RepositoryFile

from parsers.java.parser import JavaParser
from resolution.java.pipeline import JavaResolutionPipeline


def main():

    repo_root = Path(
        "tests/fixtures/java/sample-repo"
    ).resolve()

    repository = Repository(
        id="test-repo",
        name="sample-repo",
        root_path=str(repo_root),
        build_system="maven",
    )

    context = RepositoryContext(
        repository=repository,
    )

    java_file = RepositoryFile(
        path="src/main/java/com/example/order/OrderService.java",
        language="java",
        file_type="source",
        size_bytes=0,
    )

    parser = JavaParser()

    parser.parse(
        file=java_file,
        context=context,
    )

    print("\n================================")
    print("SYMBOLS")
    print("================================")

    for symbol in context.symbols:

        print(
            f"{symbol.kind:12} "
            f"{symbol.qualified_name}"
        )

    print("\n================================")
    print("RAW RELATIONSHIPS")
    print("================================")

    for relationship in context.relationships:

        print(
            f"{relationship.source_id} "
            f"{relationship.type} "
            f"{relationship.target_id}"
        )

    # ----------------------------------------------------------
    # Resolution
    # ----------------------------------------------------------

    JavaResolutionPipeline().resolve(
        context
    )

    print("\n================================")
    print("RESOLVED RELATIONSHIPS")
    print("================================")

    for relationship in context.relationships:

        print(
            f"{relationship.source_id} "
            f"{relationship.type} "
            f"{relationship.target_id}"
        )


if __name__ == "__main__":
    main()