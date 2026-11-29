from typing import Any


class ParseError(Exception):
    def __init__(self, cause: str, line: int = 1):
        self.line = line
        self.cause = cause
        super().__init__(f"Error:\nline {self.line}:\n\t{self.cause}")


class Parse():
    def __init__(self, path: str):
        self.VALID_METADATA = ("zone", "color", "max_drones")
        self.DEFAULT_METADATA: dict[str, Any] = {
            "zone": "normal", "color": None, "max_drones": 1}
        self.VALID_KEYS = ["nb_drones", "start_hub", "end_hub", "hub",
                           "connection"]
        self.path = path
        self.lines: list[str] = []
        self.valid_hub_name: list[str] = []
        self.config: list[tuple[int, str, str]] = []

    def open_file(self) -> None:
        try:
            with open(self.path, "r") as f:
                r = f.readlines()
                self.lines = r
        except FileNotFoundError:
            raise ParseError(f"file not found: '{self.path}'") from None
        except PermissionError:
            raise ParseError(f"permission denied: '{self.path}'") from None
        except IsADirectoryError:
            raise ParseError(f"'{self.path}' is a directory") from None
        except UnicodeDecodeError:
            raise ParseError(f"'{self.path}' is not a valid text file"
                             ) from None
        except OSError as e:
            raise ParseError(f"cannot open '{self.path}': {e.strerror}"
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
            key, value = key.strip(), value.strip()
            if key not in self.VALID_KEYS:
                raise ParseError(f"unknown key '{key}'", line_no)
            if not value:
                raise ParseError(f"missing value for '{key}'", line_no)
            self.config.append((line_no, key, value))
        return self.config

    def parse_nb_drones(self) -> int:
        self.config = self.parse_before()
        if not self.config:
            raise ParseError(
                "File is empty"
            )
        line_no, key, value = self.config[0]
        if key != self.VALID_KEYS[0]:
            raise ParseError("File content must begin with 'nb_drones'"
                             f" not '{key}'", line_no)
        else:
            try:
                v = int(value)
                if v < 1:
                    raise ParseError("The nb_drones can't be less than 1",
                                     line_no)
            except ValueError as e:
                raise ParseError(f"{e}", line_no)
            return v

    def parse_hub(self) -> dict[str, Any]:
        hub_fi: dict[str, Any] = {}
        for line_no, key, values in self.config:
            if key not in ("hub", "start_hub", "end_hub"):
                continue
            val = values.split(None)
            if len(val) > 4:
                raise ParseError(
                    f"Too many parameters '{values}'",
                    line_no
                )
            if len(val) not in (3, 4):
                raise ParseError(
                    f"Invalid number of values in {key}",
                    line_no
                )
            name = val[0]
            if "-" in name:
                raise ParseError(
                    f"Invalid hubs name '{name}",
                    line_no
                )
            try:
                x, y = int(val[1]), int(val[2])
            except ValueError:
                raise ParseError(
                    "Coordinates must be integers",
                    line_no
                ) from None
            metadata = (self.parse_metadata(val[3], line_no, name)
                        if len(val) == 4 else dict(self.DEFAULT_METADATA))
            hub = {"name": name, "x": x, "y": y, "metadata": metadata}
            if name in self.valid_hub_name:
                raise ParseError(
                    "Duplicate hub name",
                    line_no
                )
            self.valid_hub_name.append(name)
            if key == "hub":
                hub_fi[name] = hub
            else:
                if key in hub_fi:
                    raise ParseError(
                        f"Duplicate '{key}'",
                        line_no
                    )
                hub_fi[key] = hub
        for required in ("start_hub", "end_hub"):
            if required not in hub_fi:
                raise ParseError(
                    f"Missing '{required}'"
                )
        return hub_fi

    @staticmethod
    def hub_result(hub_fi: dict[str, Any]) -> dict[str, Any]:
        hubs = {k: v for k, v in hub_fi.items()
                if k not in ("start_hub", "end_hub")}
        return {
            "start_hub": hub_fi["start_hub"],
            "hubs": hubs,
            "end_hub": hub_fi["end_hub"],
        }
    
    def parse_metadata(self, metadata: str, line_no: int, name_hub: str
                       ) -> dict[str, str | int]:
        if not (metadata.startswith("[") or metadata.endswith("]")):
            msg = f"Invalid format for the {name_hub}'s metadata '{metadata}'"
            raise ParseError(msg, line_no)
        result = dict(self.DEFAULT_METADATA)
        seen: set[str] = set()
        for token in metadata[1:-1].split():
            key, sep, value = token.partition("=")
            if not sep or not value:
                raise ParseError(
                    f"Invalid metadata '{token}' (excpected key=value)",
                    line_no
                )
            if key not in self.VALID_METADATA:
                raise ParseError(
                    f"Unknown metadata key '{key}'",
                    line_no
                )
            if key in seen:
                raise ParseError(
                    f"Redundant metadata key '{key}'",
                    line_no
                )
            seen.add(key)
            if key == "max_drones":
                try:
                    n = int(value)
                except ValueError:
                    raise ParseError(
                        f"max_drones must be an integer, got '{value}'",
                        line_no
                    )
                if n < 1:
                    raise ParseError(
                        "max_drones must be >= 1",
                        line_no
                    )
                result[key] = n
            else:
                result[key] = value
        return result

    @staticmethod
    def check_form(x, y):
        return sorted(x.split("-")) == sorted(y.split("-"))

    def parse_connection(self) -> list[str]:
        seen = set()
        result = []
        for line_no, key, value in self.config:
            if key != "connection":
                continue
            parts = value.split("-")
            if len(parts) != 2 or not all(p.strip() for p in parts):
                raise ParseError(
                    f"Invalid value '{value}'",
                    line_no
                )
            a, b = (p.strip() for p in parts)
            pair = frozenset((a, b))
            if a == b:
                raise ParseError(
                    f"Same hub can't be connected '{a}-{b}'",
                    line_no
                )
            if a not in self.valid_hub_name and b in self.valid_hub_name:
                raise ParseError(
                    f"Hub not declared '{a}'",
                    line_no
                )
            if b not in self.valid_hub_name and a in self.valid_hub_name:
                raise ParseError(
                    f"Hub not declared '{b}'",
                    line_no
                )
            if a not in self.valid_hub_name and b not in self.valid_hub_name:
                raise ParseError(
                    f"Hubs not declared '{a}-{b}'",
                    line_no
                )
            if pair in seen:
                raise ParseError(
                    f"Redundant connection '{a}-{b}'",
                    line_no
                )
            seen.add(pair)
            # print(pair)
            result.append(f"{a}-{b}")
        return result
