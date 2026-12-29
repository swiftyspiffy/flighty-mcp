"""Compare two Flighty versions or schema JSON files in the order supplied."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__:
    from .validate_schema import ARCHIVE, Schema, load_schema, parse_schema
else:
    from validate_schema import ARCHIVE, Schema, load_schema, parse_schema

ROOT = ARCHIVE.parents[1]
VERSION = re.compile(r"v?\d[\d.-]*")
Field = dict[str, Any]
Detail = tuple[str, str]


def git(*args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            check=True,
            capture_output=True,
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
        )
    except OSError as error:
        raise ValueError("version lookup requires Git or two explicit JSON paths") from error
    except subprocess.CalledProcessError as error:
        raise ValueError("cannot read committed schemas from HEAD in this checkout") from error
    return result.stdout.decode("utf-8")


def snapshots() -> dict[str, str]:
    """Map each committed version-build to its schema blob, ignoring local edits."""
    directory = ARCHIVE.relative_to(ROOT).as_posix()
    tree = git("ls-tree", "-r", "HEAD", "--", directory)
    pattern = rf"^100\d{{3}} blob ([0-9a-f]+)\t{directory}/(\d+\.\d+\.\d+-\d+)/schema\.json$"
    found = {version: oid for oid, version in re.findall(pattern, tree, re.MULTILINE)}
    if not found:
        raise ValueError("no Flighty schema snapshots are checked in at HEAD")
    return dict(sorted(found.items(), key=lambda item: tuple(map(int, re.split(r"[.-]", item[0])))))


def resolve(value: str, versions: dict[str, str]) -> str:
    if not VERSION.fullmatch(value):
        return value
    version = value.removeprefix("v")
    if version in versions:
        return version
    matches = [key for key in versions if key.partition("-")[0] == version]
    if len(matches) > 1:
        raise ValueError(f"choose a build for {value} from {', '.join(matches)}")
    if not matches:
        raise ValueError(
            f"no checked-in schema for {value}. Available builds: {', '.join(versions)}"
        )
    return matches[0]


def read_input(value: str, versions: dict[str, str]) -> tuple[str, Schema]:
    try:
        if value in versions:
            version, build = value.split("-")
            return f"{version} ({build})", parse_schema(git("cat-file", "blob", versions[value]))
        return value, load_schema(Path(value))
    except ValueError as error:
        raise ValueError(f"{value}: {error}") from error


@dataclass
class Change:
    name: str
    kind: str
    status: str
    details: list[Detail]

    @property
    def needs_review(self) -> bool:
        return self.status == "Removed" or any(mark != "+" for mark, _ in self.details)


def field_type(field: Field) -> str:
    kind = field["type"]
    if kind == "map":
        kind = f"map<{field['value_type']}>"
    if field["repeated"]:
        kind = f"repeated {kind}"
    if field["optional"]:
        kind = f"optional {kind}"
    if "oneof" in field:
        kind += f" (oneof {field['oneof']})"
    return kind


def compare_fields(name: str, before: list[Field], after: list[Field]) -> list[Detail]:
    # Match names first so that renumbering cannot be mistaken for a rename.
    left = {f["name"] for f in before}
    right = {f["name"]: f for f in after}
    added = {f["number"]: f for f in after if f["name"] not in left}
    changed = [f for f in before if f != right.get(f["name"])]
    width = min(24, max((len(f["name"]) for f in [*changed, *added.values()]), default=0))

    def label(field: Field) -> str:
        return f"#{field['number']:<2} {field['name']:<{width}}"

    details: list[Detail] = []
    for field in sorted(changed, key=lambda f: f["number"]):
        other = right.get(field["name"]) or added.pop(field["number"], None)
        if other is None:
            details.append(("-", f"{label(field)}  {field_type(field)}"))
        else:
            differences = [
                f"{key} {field.get(key, '-')} → {other.get(key, '-')}"
                for key in sorted(field.keys() | other.keys())
                if field.get(key) != other.get(key)
            ]
            details.append(("~", f"{label(field)}  {', '.join(differences)}"))
    for _, field in sorted(added.items()):
        description = f"{label(field)}  {field_type(field)}"
        if name == "SyncChangeRequestProto" and field.get("oneof") == "change":
            details.append(("!", f"New sync action  {description}"))
        else:
            details.append(("+", description))
    return details


def compare_values(before: dict[str, int], after: dict[str, int]) -> list[Detail]:
    details = []
    values = before | after
    for symbol in sorted(values, key=lambda s: (values[s], s)):
        if symbol not in before:
            details.append(("+", f"{symbol} = {after[symbol]}"))
        elif symbol not in after:
            details.append(("-", f"{symbol} = {before[symbol]}"))
        elif before[symbol] != after[symbol]:
            details.append(("~", f"{symbol} = {before[symbol]} → {after[symbol]}"))
    return details


def compare(before: Schema, after: Schema) -> list[Change]:
    changes = []
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name, {}), after.get(name, {})
        kind = (new or old)["kind"]
        status = "Added" if not old else "Removed" if not new else "Updated"
        if old and new and old["kind"] != new["kind"]:
            details = [("~", f"kind {old['kind']} → {new['kind']}")]
        elif kind == "enum":
            details = compare_values(old.get("values", {}), new.get("values", {}))
        else:
            details = compare_fields(name, old.get("fields", []), new.get("fields", []))
        if details or status != "Updated":
            changes.append(Change(name, kind, status, details))
    return changes


def counts(schema: Schema) -> dict[str, int]:
    messages = sum(d["kind"] == "message" for d in schema.values())
    return {
        "Definitions": len(schema),
        "Messages": messages,
        "Enums": len(schema) - messages,
        "Fields": sum(len(d.get("fields", [])) for d in schema.values()),
        "Enum values": sum(len(d.get("values", {})) for d in schema.values()),
    }


def report(title: str, before: Schema, after: Schema, *, summary: bool, color: bool) -> bool:
    changes = compare(before, after)
    review = sum(c.needs_review for c in changes)
    groups = {s: [c for c in changes if c.status == s] for s in ("Removed", "Updated", "Added")}
    width = min(92, max(44, shutil.get_terminal_size((88, 24)).columns - 2))
    use_unicode = (sys.stdout.encoding or "").lower() == "utf-8"

    def paint(text: str, style: str) -> str:
        return f"\033[{style}m{text}\033[0m" if color else text

    def line(text: str, style: str, indent: int = 2) -> None:
        if not use_unicode:
            text = text.replace("→", "->").replace("─", "-").replace("━", "=")
        wrapped = textwrap.fill(
            text,
            width=width,
            initial_indent=" " * indent,
            subsequent_indent=" " * (indent + 3),
            break_on_hyphens=False,
        )
        print(paint(wrapped, style))

    line(f"FLIGHTY   {title}", "1;36")
    line("━" * (width - 2), "36")
    verdict = "Additions only" if changes else "No schema differences"
    if review:
        verdict = f"Review required for {review} definition{'s' if review != 1 else ''}"
    line(verdict, "1;33" if review else "1;32")
    if changes:
        line("    ".join(f"{len(groups[s])} {s.lower()}" for s in reversed(groups)), "1")
    print()
    line(f"{'Schema':<14}{'Before':>9}{'After':>9}{'Change':>9}", "1")
    line("─" * 41, "2")
    right = counts(after)
    for label, old in counts(before).items():
        new = right[label]
        delta = new - old
        change = f"{delta:+,}" if delta else "0"
        style = "32" if delta > 0 else "31" if delta < 0 else "2"
        print(f"  {label:<14}{old:>9,}{new:>9,}{paint(change.rjust(9), style)}")

    if not summary:
        styles = {"+": "32", "-": "31", "~": "33", "!": "1;33"}
        for status, items in groups.items():
            if not items:
                continue
            print()
            heading = f"{status.upper()}  {len(items)}  "
            line(heading.ljust(width - 2, "─"), "1;36")
            for change in sorted(items, key=lambda c: not c.needs_review):
                print()
                flag = "  [review]" if change.needs_review else ""
                line(f"{change.name}  {change.kind}{flag}", "1", 4)
                for mark, text in change.details:
                    line(f"{mark}  {text}", styles[mark], 6)
    return bool(review)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", nargs="?", help="baseline version, version-build or JSON path")
    parser.add_argument("after", nargs="?", help="target version, version-build or JSON path")
    parser.add_argument("--list", action="store_true", help="list checked-in versions and builds")
    parser.add_argument("--summary", action="store_true", help="show only the overview")
    parser.add_argument("--no-color", action="store_true", help="disable terminal colors")
    args = parser.parse_args()
    if args.list and args.before:
        parser.error("--list takes no versions")
    if not args.list and not (args.before and args.after):
        parser.error("provide two versions or use --list to see available builds")

    try:
        if args.list:
            print("\n".join(snapshots()))
            return 0
        inputs = (args.before, args.after)
        versions = snapshots() if any(VERSION.fullmatch(v) for v in inputs) else {}
        resolved = [resolve(v, versions) for v in inputs]
        (left, before), (right, after) = [read_input(v, versions) for v in resolved]
    except ValueError as error:
        parser.error(str(error))

    color = (
        sys.stdout.isatty()
        and not args.no_color
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    )
    return int(report(f"{left}  →  {right}", before, after, summary=args.summary, color=color))


if __name__ == "__main__":
    raise SystemExit(main())
