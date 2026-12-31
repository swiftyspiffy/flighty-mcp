# Flighty protobuf schemas

Each directory identifies a Flighty iOS version and build. Its `schema.json`
contains the messages and enums supported by flighty-mcp for that version.
The server continues to use the [current schema](../../src/flighty_mcp/data/schema.json).

| Flighty iOS | Build | Messages | Enums | Definitions | Details |
| --- | ---: | ---: | ---: | ---: | --- |
| [4.12.8](4.12.8-4932/schema.json) | 4932 | 281 | 101 | 382 | [Metadata](4.12.8-4932/metadata.json) |
| [4.12.7](4.12.7-4929/schema.json) | 4929 | 281 | 101 | 382 | [Metadata](4.12.7-4929/metadata.json) |
| [4.12.5](4.12.5-4919/schema.json) | 4919 | 277 | 100 | 377 | [Metadata](4.12.5-4919/metadata.json) |
| [4.12.4](4.12.4-4909/schema.json) | 4909 | 258 | 90 | 348 | [Metadata](4.12.4-4909/metadata.json) |
| [4.12.0](4.12.0-4875/schema.json) | 4875 | 249 | 76 | 325 | [Metadata](4.12.0-4875/metadata.json) |
| [4.11.1](4.11.1-4818/schema.json) | 4818 | 224 | 57 | 281 | [Metadata](4.11.1-4818/metadata.json) |

The 4.12.8 and 4.12.7 snapshots are identical. Each build has its own entry
so you can compare either one with another version.

Differences can include corrections to the MCP schema. For example, the
4.12.5 snapshot corrects four diagnostic fields from `int32` to `sint32`.
Its `metadata.json` records the affected messages and field numbers.

## Compare two versions

Run [compare_schema.py](../../scripts/compare_schema.py) from the repository
root with Python 3.11 or later and Git. The first version is the baseline.

```sh
python scripts/compare_schema.py --list
python scripts/compare_schema.py 4.12.7 4.12.8
python scripts/compare_schema.py 4.12.5 4.12.7
```

Version arguments select the exact `schema.json` committed at `HEAD`. Local
edits do not affect the report. If a version is missing, the command lists
the available builds. If a version has multiple builds, specify the full
identifier, such as `4.12.5-4919`.

The report starts with an overview. Use `--summary` to stop there.

```text
  FLIGHTY   4.12.5 (4919)  →  4.12.7 (4929)
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Additions only
  5 added    2 updated    0 removed

  Schema           Before    After   Change
  ─────────────────────────────────────────
  Definitions         377      382       +5
  Messages            277      281       +4
  Enums               100      101       +1
  Fields            1,465    1,481      +16
  Enum values         520      524       +4
```

The full report groups fields and enum values by definition. It marks
additions with `+`, removals with `-`, changes with `~` and new sync actions
with `!`. A definition marked `[review]` contains a removal, a change to an
existing member or kind, or a new sync action. Both schemas are validated
before comparison. Ordering is ignored.

To include local edits, pass a JSON path for either input. Comparing two
paths requires only Python. Redirected output automatically omits color.
Use `--no-color` or set `NO_COLOR` for plain terminal output.

```sh
python scripts/compare_schema.py 4.12.8-4932 src/flighty_mcp/data/schema.json
```

## Validate schemas

[validate_schema.py](../../scripts/validate_schema.py) reads all snapshots
in the working tree by default. Pass version-build identifiers or JSON paths
to select individual files. It checks definition structure, duplicate keys,
field names and numbers, type references, maps, `oneof` membership and enum
values.

```sh
python scripts/validate_schema.py
python scripts/validate_schema.py 4.12.8-4932
```

## Exit codes

| Exit code | Validation | Comparison |
| --- | --- | --- |
| 0 | Valid | Identical or additions only |
| 1 | Invalid schema | Changes requiring review |
| 2 | Invalid arguments or no snapshots | Invalid input, missing version or ambiguous build |
