from _zone import Zone
from typing import Any
from enum import Enum


class ZoneType(Enum):
    NORMAL = 1
    RESTRICTED = 2
    PRIORITY = 0.99
    BLOCKED = 0

class Graph:
    def __init__(self):
        pass

    @classmethod
    def create_zone(self, config: dict[str, Any]) -> list[Zone]:
        zone = []
        for key in config:
            zone.append(Zone.from_dict(config[key]))
        return zone

    @classmethod
    def create_connection(self,
                          config: list[tuple[dict[str, Any], dict[str, Any]]],
                          hub_list: list[Zone]):
        connection: dict = {}
        v = 0
        for c, _ in config:
            for key, value in c.items():
                for hub in hub_list:
                    if hub.name == value and hub.name != "blocked":
                        for zone_type in ZoneType:
                            if zone_type.name == hub.zone.upper():
                                v = zone_type.value
                                break
                    
                if v != 0:
                    connection.setdefault(key, {})[value] = v
        return connection
