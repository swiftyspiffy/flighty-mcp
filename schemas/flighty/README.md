# Flighty protobuf schemas

Each directory identifies a Flighty iOS version and build. Its `schema.json`
contains the messages and enums supported by flighty-mcp for that version.
The server continues to use the [current schema](../../src/flighty_mcp/data/schema.json).

| Flighty iOS | Build | Messages | Enums | Definitions | Details |
| --- | ---: | ---: | ---: | ---: | --- |
| [4.12.7](4.12.7-4929/schema.json) | 4929 | 281 | 101 | 382 | [Metadata](4.12.7-4929/metadata.json) |
| [4.12.5](4.12.5-4919/schema.json) | 4919 | 277 | 100 | 377 | [Metadata](4.12.5-4919/metadata.json) |
| [4.12.4](4.12.4-4909/schema.json) | 4909 | 258 | 90 | 348 | [Metadata](4.12.4-4909/metadata.json) |
| [4.12.0](4.12.0-4875/schema.json) | 4875 | 249 | 76 | 325 | [Metadata](4.12.0-4875/metadata.json) |
| [4.11.1](4.11.1-4818/schema.json) | 4818 | 224 | 57 | 281 | [Metadata](4.11.1-4818/metadata.json) |

Differences can include corrections to the MCP schema. For example, the
4.12.5 snapshot corrects four diagnostic fields from `int32` to `sint32`.
Its `metadata.json` records the affected messages and field numbers.

## Validate and compare

Run these commands from the repository root with Python 3.11 or later.
Both scripts use only the standard library and read schema JSON files.

```sh
python scripts/validate_schema.py
python scripts/compare_schema.py 4.12.5-4919 4.12.7-4929
python scripts/compare_schema.py 4.12.7-4929 src/flighty_mcp/data/schema.json
```

[Validation](../../scripts/validate_schema.py) checks all snapshots by default.
Pass one or more version-build identifiers or JSON paths to select specific
schemas. It checks definition structure, duplicate keys, field names and
numbers, type references, maps, `oneof` membership and enum values.

[Comparison](../../scripts/compare_schema.py) validates both inputs and ignores
ordering. It lists additions separately from removals, changed definitions
and new sync actions. Review entries identify differences that deserve
inspection, including changes to field types, numbers and names.

| Exit code | Validation | Comparison |
| --- | --- | --- |
| 0 | Valid | Identical or additions only |
| 1 | Invalid schema | Changes requiring review |
| 2 | Invalid arguments or no snapshots | Invalid arguments or schema |
