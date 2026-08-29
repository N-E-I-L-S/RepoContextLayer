from dataclasses import dataclass, field

from .repository import Repository
from .symbol import Symbol
from .relationship import Relationship


@dataclass
class RepositoryContext:

    repository: Repository

    symbols: list[Symbol] = field(
        default_factory=list
    )

    relationships: list[Relationship] = field(
        default_factory=list
    )

    files: list[str] = field(
        default_factory=list
    )

    def add_symbol(
        self,
        symbol: Symbol,
    ) -> None:

        self.symbols.append(symbol)

    def add_relationship(
        self,
        relationship: Relationship,
    ) -> None:

        self.relationships.append(
            relationship
        )