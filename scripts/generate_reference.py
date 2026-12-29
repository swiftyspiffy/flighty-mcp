"""Regenerate public API tables from the shipped endpoint/schema contract."""

from pathlib import Path

from flighty_mcp.endpoints import ENDPOINTS, SYNC_PERMISSIONS
from flighty_mcp.proto import SCHEMA


def access(flags: tuple[str, ...]) -> str:
    if not flags:
        return "Read"
    labels = [flag.removeprefix("FLIGHTY_ALLOW_").removesuffix("_WRITES") for flag in flags[1:]]
    return " + ".join(["Write", *(label.replace("_", " ").capitalize() for label in labels)])


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    legend = "All changes require writes. See [permission settings](usage.md#writes) for additional requirements."
    table = [
        legend,
        "",
        "| Tool/operation | HTTP | Access | Request schema | Response schema |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, endpoint in ENDPOINTS.items():
        permissions = access(endpoint.required_flags)
        if name == "apply_changes":
            permissions += " (see [actions](sync-actions.md))"
        table.append(
            f"| `{name}` | `{endpoint.method} {endpoint.path}` | {permissions} | `{endpoint.request or ('JSON' if endpoint.json_body else 'none')}` | `{endpoint.response or ('binary image' if endpoint.binary_response else 'acknowledgment/JSON')}` |"
        )
    actions = [
        legend,
        "",
        "Deleting a When to Leave plan also requires destructive writes.",
        "",
        "| Action | Tag | Access | Payload schema |",
        "| --- | --- | --- | --- |",
    ]
    for field in SCHEMA["SyncChangeRequestProto"]["fields"]:
        if field.get("oneof") == "change":
            name = field["json_name"]
            actions.append(
                f"| `{name}` | {field['number']} | {access(SYNC_PERMISSIONS[name])} | `{field['type']}` |"
            )
    for filename, text in [("endpoints.md", table), ("sync-actions.md", actions)]:
        (root / "docs" / filename).write_text("\n".join(text) + "\n")


if __name__ == "__main__":
    main()
