from dataclasses import dataclass


@dataclass
class Drone:
    idx: int
    path: list[str]
    idx_pos: int = 0
