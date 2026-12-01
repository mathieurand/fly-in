from dataclasses import dataclass


@dataclass
class Connection:
    A: str
    B: str
    mlc: int = 1
