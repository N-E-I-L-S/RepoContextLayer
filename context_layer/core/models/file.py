from dataclasses import dataclass, field


@dataclass
class RepositoryFile:

    path: str

    language: str | None

    file_type: str

    size_bytes: int

    symbols: list[str] = field(
        default_factory=list
    )