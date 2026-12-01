from dataclasses import dataclass
from typing import Any


@dataclass
class Zone:
    name: str
    x: int
    y: int
    metadata: dict[str, Any]
