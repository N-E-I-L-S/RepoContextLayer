from dataclasses import dataclass, field
from typing import Any

from .location import SourceLocation


@dataclass
class Symbol:

    id: str

    repository_id: str

    name: str

    qualified_name: str

    kind: str

    language: str

    location: SourceLocation

    signature: str | None = None

    parent_id: str | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def __hash__(self):
        return hash(self.id)