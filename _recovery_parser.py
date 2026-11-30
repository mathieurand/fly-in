from typing import Any


class ParseError(Exception):
    def __init__(self, cause: str, line: int = 1):
        self.line = line
        self.cause = cause
        super().__init__(f"Error:\nline {self.line}:\n\t{self.cause}")


class Parse():
    def __init__(self, path: str):
        self.seen_connection: set[frozenset[str]] = set()
        self.VALID_METADATA = ("zone", "color", "max_drones")
        self.VALID_ZONE_TYPE = ["normal", "blocked", "restricted", "priority"]
        self.DEFAULT_METADATA: dict[str, Any] = {
            "zone": "normal", "color": None, "max_drones": 1}
        self.VALID_KEYS = ["nb_drones", "start_hub", "end_hub", "hub",
                           "connection"]
        self.coord_seen: set[tuple[int, int]] = set()
        self.valid_connection: list[Any] = []
        self.valid_config: dict[str, Any] = {}
        self.hub_fi: dict[str, Any] = {}
        self.path = path
        self.lines: list[str] = []
        self.valid_hub_name: set[str] = set()
        self.config: list[tuple[int, str, str]] = []
        self.nb_drones = 1

    def open_file(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                r = f.readlines()
                self.lines = r
        except FileNotFoundError:
            raise ParseError(f"File not found: '{self.path}'") from None
        except PermissionError:
            raise ParseError(f"Permission denied: '{self.path}'") from None
        except IsADirectoryError:
            raise ParseError(f"'{self.path}' is a directory") from None
        except UnicodeDecodeError:
            raise ParseError(f"'{self.path}' is not a valid text file"
                             ) from None
        except OSError as e:
            raise ParseError(f"Cannot open '{self.path}': {e.strerror}"
                             ) from None

    @staticmethod
    def erase_comment(text: str) -> str:
        return text.split("#", 1)[0]

    def parse_before(self) -> list[tuple[int, str, str]]:
        self.config = []
        for line_no, raw in enumerate(self.lines, start=1):
            line = self.erase_comment(raw).strip()
            if not line:
                continue
            key, sep, value = line.partition(":")
            if not sep:
                raise ParseError(
                    f"Invalid configuration in '{line}'",
                    line_no
                )
            if key != key.strip():
                raise ParseError(
                    f"Invalid key '{key}'",
                    line_no
                )
            key, value = key.strip(), value.strip()
            if key not in self.VALID_KEYS:
                raise ParseError(f"unknown key '{key}'", line_no)
            if not value:
                raise ParseError(f"missing value for '{key}'", line_no)
            self.config.append((line_no, key, value))
        return self.config

    def parse_nb_drones(self) -> None:
        if not self.config:
            raise ParseError("File has no configuration (empty or only"
                             " comments)")
        line_no, key, value = self.config[0]
        if key != self.VALID_KEYS[0]:
            raise ParseError(
                "File content must begin with 'nb_drones'"
                f" not '{key}'",
                line_no
            )
        try:
            v = int(value)
        except ValueError:
            raise ParseError(
                f"nb_drones must be an integer, got '{value}'",
                line_no
            ) from None
        if v < 1:
            raise ParseError(
                "The nb_drones can't be less than 1",
                line_no
            )
        self.nb_drones = v

    def parse_metadata(self, metadata: str, line_no: int, name_hub: str
                       ) -> dict[str, Any]:
        if not (metadata.startswith("[") and metadata.endswith("]")):
            msg = f"Invalid format for the {name_hub}'s metadata '{metadata}'"
            raise ParseError(msg, line_no)
        result = dict(self.DEFAULT_METADATA)
        seen: set[str] = set()
        for token in metadata[1:-1].split():
            key, sep, value = token.partition("=")
            if not sep or not value:
                raise ParseError(
                    f"Invalid metadata '{token}' (expected key=value)",
                    line_no
                )
            if key not in self.VALID_METADATA:
                raise ParseError(
                    f"Unknown metadata key '{key}'",
                    line_no
                )
            if key in seen:
                raise ParseError(
                    f"Duplicate metadata key '{key}'",
                    line_no
                )
            seen.add(key)
            if key == "zone":
                if value not in self.VALID_ZONE_TYPE:
                    raise ParseError(
                        f"Invalid zone type '{value}'",
                        line_no
                    )
            if key == "max_drones":
                try:
                    n = int(value)
                except ValueError:
                    raise ParseError(
                        f"max_drones must be an integer, got '{value}'",
                        line_no
                    ) from None
                if n < 1:
                    raise ParseError(
                        "max_drones must be >= 1",
                        line_no
                    )
                result[key] = n
            else:
                result[key] = value
        return result

    def parse_hub(self, line_no: int, key: str, value: Any
                  ) -> None:
        head, bracket, rest = value.partition("[")
        val = head.split(None)
        if len(val) > 3:
            if len(val) == 4:
                raise ParseError(
                    f"Invalid value in metadata '{val[3]}'",
                    line_no
                )
            else:
                raise ParseError(
                    f"Too many parameters '{value}'",
                    line_no
                )
        if len(val) != 3:
            raise ParseError(
                f"Invalid number of values in '{key}'",
                line_no
            )
        name = val[0]
        if "-" in name:
            raise ParseError(
                f"Invalid hubs name '{name}'",
                line_no
            )
        try:
            x, y = int(val[1]), int(val[2])
        except ValueError:
            raise ParseError(
                "Coordinates must be integers",
                line_no
            ) from None
        if (x, y) in self.coord_seen:
            raise ParseError(
                f"Duplicate coordinates '{x, y}'",
                line_no
            )
        if name in self.valid_hub_name:
            raise ParseError(
                "Duplicate hub name",
                line_no
            )
        metadata = (self.parse_metadata(bracket + rest, line_no, name)
                    if bracket else dict(self.DEFAULT_METADATA))
        if key != "hub" and key in self.hub_fi:
            raise ParseError(
                f"Duplicate key '{key}'",
                line_no
            )
        hub = {"name": name, "x": x, "y": y, "metadata": metadata}
        self.coord_seen.add((x, y))
        self.valid_hub_name.add(name)
        if key == "hub":
            self.hub_fi[name] = hub
        else:
            self.hub_fi[key] = hub

    def parse_connection(self, line_no: int, key: str, value: Any
                         ) -> None:
        v, meta_dict = self.parse_connection_meta(line_no, key, value)
        connection_dict = {}
        parts = v.split("-")
        if len(parts) != 2 or not all(p.strip() for p in parts):
            raise ParseError(
                f"Invalid value '{value}'",
                line_no
            )
        a, b = (p.strip() for p in parts)
        if a == b:
            raise ParseError(
                f"hub can't connect to itself '{a}-{b}'",
                line_no
            )
        pair = frozenset((a, b))
        if pair in self.seen_connection:
            raise ParseError(
                f"Duplicate connection '{a}-{b}'",
                line_no
            )
        missing = [h for h in (a, b) if h not in self.valid_hub_name]
        if missing:
            raise ParseError(
                f"Hub not declared {', '.join(missing)}",
                line_no
            )
        connection_dict[a] = b
        self.seen_connection.add(pair)
        self.valid_connection.append((connection_dict, meta_dict))

    def parse_connection_meta(self, line_no: int, key: str, value: str
                              ) -> tuple[str, dict[str, int]]:
        meta_dict: dict[str, int] = {}
        parts = value.split(None, 1)
        if len(parts) == 2:
            v, meta = parts
            if not (meta.startswith("[") and meta.endswith("]")):
                raise ParseError(
                    f"Invalid connection configuration '{meta}'",
                    line_no
                )
            meta = meta[1:-1].strip()
            name, sep, val = meta.partition("=")
            if name != "max_link_capacity" or not sep:
                raise ParseError(
                    f"Invalid metadata '{meta}'",
                    line_no
                )
            try:
                x = int(val)
            except ValueError:
                raise ParseError(
                    f"max_link_capacity must be an integer, got '{val}'",
                    line_no
                ) from None
            if x < 1:
                raise ParseError(
                    f"the max link capacity cannot be less than 1 '{x}'",
                    line_no
                )
            meta_dict[name] = x
            return (v, meta_dict)
        else:
            meta_dict["max_link_capacity"] = 1
            return (value, meta_dict)

    def main_parsing(self) -> dict[str, Any]:
        self.open_file()
        self.parse_before()
        self.parse_nb_drones()
        for line_no, key, value in self.config[1:]:
            if key == "nb_drones":
                raise ParseError("Duplicate key 'nb_drones'", line_no)
            elif key in ["start_hub", "end_hub", "hub"]:
                self.parse_hub(line_no, key, value)
            elif key == "connection":
                self.parse_connection(line_no, key, value)
        for required in ("start_hub", "end_hub"):
            if required not in self.hub_fi:
                raise ParseError(
                    f"Missing '{required}' in configuration file"
                )
        self.valid_config["nb_drones"] = self.nb_drones
        self.valid_config["hub"] = self.hub_fi
        self.valid_config["connection"] = self.valid_connection
        return self.valid_config
