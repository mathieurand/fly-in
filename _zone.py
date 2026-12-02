from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Zone:
    name: str
    x: int
    y: int
    zone: str
    color: str | None = None
    max_drones: int = 1

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Zone":
        meta = data["metadata"]
        return cls(
            name=data["name"],
            x=data["x"],
            y=data["y"],
            zone=meta["zone"],
            color=meta["color"],
            max_drones=meta["max_drones"]
        )
