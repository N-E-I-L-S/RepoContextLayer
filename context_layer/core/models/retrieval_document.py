
from dataclasses import dataclass


@dataclass
class RetrievalDocument:

    id: str

    repository_id: str

    content: str

    source_type: str

    language: str | None

    symbol_id: str | None

    file_path: str

    start_line: int | None

    end_line: int | None

    metadata: dict = None