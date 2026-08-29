from dataclasses import dataclass, field
from typing import Any


@dataclass
class Repository:

    id: str

    name: str

    root_path: str

    build_system: str

    java_version: str | None = None

    source_roots: list[str] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )