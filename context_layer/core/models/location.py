
from core.models.file import dataclass

@dataclass
class SourceLocation:
    file: str
    start_line: int
    end_line: int
    start_column: int | None = None
    end_column: int | None = None