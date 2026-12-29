"""Validate one or more protobuf schema JSON files using the standard library."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ARCHIVE = Path(__file__).resolve().parents[1] / "schemas" / "flighty"
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SCALARS = {
    "bool",
    "bytes",
    "double",
    "float",
    "string",
    "int32",
    "int64",
    "uint32",
    "uint64",
    "sint32",
    "sint64",
    "fixed32",
    "fixed64",
    "sfixed32",
    "sfixed64",
}
WELL_KNOWN = {
    "google.protobuf.Any",
    "google.protobuf.Empty",
    "google.protobuf.Struct",
    "google.protobuf.Timestamp",
    "google.protobuf.Value",
    "google.protobuf.ListValue",
    "google.protobuf.NullValue",
}
Schema = dict[str, dict[str, Any]]


def schema_path(value: str) -> Path:
    if re.fullmatch(r"\d+\.\d+\.\d+-\d+", value):
        return ARCHIVE / value / "schema.json"
    return Path(value)


def schema_label(path: Path) -> str:
    return path.parent.name if path.parent.parent == ARCHIVE else path.name


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON key {name!r}")
        result[name] = value
    return result


def validate_message(name: str, fields: Any, types: set[str]) -> None:
    if not isinstance(fields, list):
        raise ValueError(f"{name} needs a fields array")
    required = {"name", "json_name", "number", "type", "repeated", "optional"}
    allowed = required | {"oneof", "value_type"}
    seen: dict[str, set[Any]] = {"name": set(), "json_name": set(), "number": set()}
    for index, field in enumerate(fields):
        where = f"{name}.fields[{index}]"
        if not isinstance(field, dict) or not required <= field.keys() <= allowed:
            raise ValueError(f"{where} has missing or unexpected attributes")
        for key in ("name", "json_name", "oneof"):
            if key in field and (
                not isinstance(field[key], str) or not IDENTIFIER.fullmatch(field[key])
            ):
                raise ValueError(f"{where} has an invalid {key}")
        tag = field["number"]
        if type(tag) is not int or not 1 <= tag < 2**29 or 19000 <= tag <= 19999:
            raise ValueError(f"{where} has an invalid or reserved field number")
        for key, values in seen.items():
            if field[key] in values:
                raise ValueError(f"{where} repeats {key} {field[key]!r}")
            values.add(field[key])
        if any(type(field[k]) is not bool for k in ("optional", "repeated")):
            raise ValueError(f"{where} requires boolean optional and repeated flags")
        is_map = field["type"] == "map"
        if is_map != ("value_type" in field):
            raise ValueError(f"{where} requires value_type exactly for maps")
        # Both repeated flag values occur on maps in the schema format.
        if field["optional"] and (is_map or field["repeated"]):
            raise ValueError(f"{where} cannot be optional and repeated or a map")
        if "oneof" in field and (is_map or field["optional"] or field["repeated"]):
            raise ValueError(f"{where} has incompatible oneof membership")
        target = field["value_type"] if is_map else field["type"]
        if not isinstance(target, str) or target not in types:
            raise ValueError(f"{where} has an unknown type {target!r}")


def load_schema(path: Path) -> Schema:
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ValueError(error.strerror) from error
    return parse_schema(content)


def parse_schema(content: str) -> Schema:
    data = json.loads(content, object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or not data:
        raise ValueError("expected a nonempty object of definitions")
    types = set(data) | SCALARS | WELL_KNOWN
    for name, definition in data.items():
        if not all(IDENTIFIER.fullmatch(part) for part in name.split(".")):
            raise ValueError(f"invalid definition name {name!r}")
        if not isinstance(definition, dict):
            raise ValueError(f"{name} must be an object")
        if definition.get("kind") == "message" and definition.keys() == {"kind", "fields"}:
            validate_message(name, definition["fields"], types)
        elif definition.get("kind") == "enum" and definition.keys() == {"kind", "values"}:
            values = definition["values"]
            if not isinstance(values, dict) or 0 not in values.values():
                raise ValueError(f"{name} needs an enum value numbered zero")
            for symbol, value in values.items():
                if (
                    not IDENTIFIER.fullmatch(symbol)
                    or type(value) is not int
                    or not -(2**31) <= value < 2**31
                ):
                    raise ValueError(f"{name} has an invalid enum member {symbol!r}")
        else:
            raise ValueError(f"{name} must define a message or enum")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schemas", nargs="*", type=schema_path, help="version-build or JSON path")
    paths = parser.parse_args().schemas or sorted(ARCHIVE.glob("*/schema.json"))
    if not paths:
        parser.error("no schemas found")
    status = 0
    for path in paths:
        try:
            data = load_schema(path)
        except ValueError as error:
            print(f"{schema_label(path)}: {error}", file=sys.stderr)
            status = 1
        else:
            print(f"{schema_label(path)}: {len(data)} definitions")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
