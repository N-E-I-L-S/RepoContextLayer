from attr import dataclass

@dataclass
class DocumentChunk:

    id: str

    repository_id: str

    source_file: str

    content: str

    title: str | None

    start_line: int | None

    end_line: int | None

    metadata: dict = None