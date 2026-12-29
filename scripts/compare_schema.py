"""Compare two schema JSON files, grouping additions and changes that need review."""

from __future__ import annotations

import argparse
from typing import Any

if __package__:
    from .validate_schema import Schema, load_schema, schema_label, schema_path
else:
    from validate_schema import Schema, load_schema, schema_label, schema_path


def compare(before: Schema, after: Schema) -> tuple[list[str], list[str]]:
    additions: list[str] = []
    review: list[str] = []
    for name in sorted(before.keys() | after.keys()):
        old = before.get(name)
        new = after.get(name)
        if new is None:
            review.append(f"Removed definition {name}")
            continue
        if old is None:
            additions.append(f"New {new['kind']} {name}")
            old = {"fields": [], "values": {}}
        elif old["kind"] != new["kind"]:
            review.append(f"{name} changed from {old['kind']} to {new['kind']}")
            continue

        if new["kind"] == "enum":
            left, right = old["values"], new["values"]
            for symbol in sorted(left.keys() | right.keys()):
                if symbol not in left:
                    additions.append(f"{name}.{symbol} = {right[symbol]}")
                elif symbol not in right:
                    review.append(f"Removed {name}.{symbol} = {left[symbol]}")
                elif left[symbol] != right[symbol]:
                    review.append(f"{name}.{symbol} renumbered {left[symbol]} -> {right[symbol]}")
        else:
            compare_fields(name, old["fields"], new["fields"], additions, review)
    return additions, review


def compare_fields(
    name: str,
    before: list[dict[str, Any]],
    after: list[dict[str, Any]],
    additions: list[str],
    review: list[str],
) -> None:
    # Prefer stable names to detect renumbering, then match remaining fields by tag.
    left = {field["name"] for field in before}
    right = {field["name"]: field for field in after}
    new_by_tag = {f["number"]: f for f in after if f["name"] not in left}
    for field in sorted(before, key=lambda f: f["number"]):
        tag = field["number"]
        label = f"{name}.{field['name']} (#{tag})"
        other = right.get(field["name"])
        if other is None:
            other = new_by_tag.pop(tag, None)
        if other is None:
            review.append(f"Removed {label}")
            continue
        differences = [
            f"{key} {field.get(key, '-')} -> {other.get(key, '-')}"
            for key in sorted(field.keys() | other.keys())
            if field.get(key) != other.get(key)
        ]
        if differences:
            review.append(f"{label}  {', '.join(differences)}")
    for tag, field in sorted(new_by_tag.items()):
        label = f"{name}.{field['name']} (#{tag}, {field['type']})"
        if name == "SyncChangeRequestProto" and field.get("oneof") == "change":
            review.append(f"New sync action {label}")
        else:
            additions.append(label)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=schema_path, help="older version-build or JSON path")
    parser.add_argument("after", type=schema_path, help="newer version-build or JSON path")
    args = parser.parse_args()
    schemas = []
    for path in (args.before, args.after):
        try:
            schemas.append(load_schema(path))
        except ValueError as error:
            parser.error(f"{schema_label(path)}: {error}")
    before, after = schemas
    additions, review = compare(before, after)
    print(f"{schema_label(args.before)} -> {schema_label(args.after)}")
    print(f"Definitions: {len(before)} -> {len(after)}")
    for title, items in (("Additions", additions), ("Review", review)):
        print(f"{title} ({len(items)})")
        for item in items:
            print(f"  {item}")
    return 1 if review else 0


if __name__ == "__main__":
    raise SystemExit(main())
