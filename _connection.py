from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Connection:
    A: str
    B: str
    mlc: int = 1

    @classmethod
    def from_str(cls, item: tuple[dict[str, str], dict[str, Any]]
                 ) -> "Connection":
        link, meta = item
        (A, B), = link.items()
        return cls(A, B, meta["max_link_capacity"])
