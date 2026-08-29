from dataclasses import dataclass, field
from typing import Any


@dataclass
class Relationship:

    source_id: str

    target_id: str

    type: str

    metadata: dict[str, Any] = field(
        default_factory=dict
    )