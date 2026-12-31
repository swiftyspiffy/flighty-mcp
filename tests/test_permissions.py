"""Permission policy, MCP discovery and preflight checks. No live account access."""

from __future__ import annotations

from dataclasses import replace

import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError

from flighty_mcp import proto
from flighty_mcp.client import FlightyClient
from flighty_mcp.config import Settings
from flighty_mcp.endpoints import ENDPOINTS, SYNC_PERMISSIONS
from flighty_mcp.errors import FlightyError, WritesDisabled
from flighty_mcp.server import TOOL_PERMISSIONS, create_server

from .conftest import FLIGHT, OTHER, SYNC, TOKEN, mock_sync

DEFAULTS = {
    "FLIGHTY_ALLOW_WRITES": True,
    "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES": False,
    "FLIGHTY_ALLOW_SOCIAL_WRITES": False,
    "FLIGHTY_ALLOW_ACCOUNT_WRITES": False,
    "FLIGHTY_ALLOW_ACCOUNT_DELETION": False,
    "FLIGHTY_ALLOW_TELEMETRY": False,
}


@pytest.mark.parametrize("flag", DEFAULTS)
def test_flags_and_defaults(monkeypatch: pytest.MonkeyPatch, flag: str) -> None:
    assert Settings().write_flags() == Settings.from_env().write_flags() == DEFAULTS
    monkeypatch.setenv(flag, str(not DEFAULTS[flag]))
    assert Settings.from_env().write_flags() == {**DEFAULTS, flag: not DEFAULTS[flag]}
    monkeypatch.setenv(flag, "invalid")
    with pytest.raises(FlightyError, match=flag):
        Settings.from_env()


async def test_every_mutation_has_an_explicit_policy(writer: FlightyClient) -> None:
    actions = {
        f["json_name"]
        for f in proto.SCHEMA["SyncChangeRequestProto"]["fields"]
        if f.get("oneof") == "change"
    }
    assert set(SYNC_PERMISSIONS) == actions
    all_enabled = replace(writer.settings, allow_account_deletion=True)
    tools = await create_server(FlightyClient(all_enabled)).list_tools()
    assert set(TOOL_PERMISSIONS) == {t.name for t in tools if not t.annotations.read_only_hint}
    for required in [*TOOL_PERMISSIONS.values(), *SYNC_PERMISSIONS.values()]:
        assert required[0] == "FLIGHTY_ALLOW_WRITES"
        assert set(required) <= DEFAULTS.keys()
    for endpoint in ENDPOINTS.values():
        if "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES" in endpoint.required_flags:
            assert endpoint.destructive


async def test_default_discovery_and_guidance_are_local_and_credential_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FLIGHTY_TOKEN")
    server = create_server(FlightyClient(Settings(build_token="synthetic-private")))
    tools = await server.list_tools()
    assert {t.name for t in tools if not t.annotations.read_only_hint} == {
        "subscribe_flight",
        "subscribe_random_flight",
        "apply_changes",
        "change_friend_setting",
        "save_when_to_leave_plan",
        "change_when_to_leave_plan",
        "set_flight_archived",
        "set_flight_mine",
        "update_ticket",
        "set_flight_note",
        "upsert_manual_flight",
        "start_live_activity",
    }
    info = (await server.call_tool("get_endpoint_catalog", {})).structured_content
    assert info["write_flags"] == DEFAULTS
    assert "synthetic-private" not in str(info) + server.instructions
    assert info["disabled_tools"]["delete_flight"] == ["FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true"]
    assert info["disabled_tools"]["delete_account"] == ["FLIGHTY_ALLOW_ACCOUNT_DELETION=true"]
    assert info["plan_delete_flags"] == ["FLIGHTY_ALLOW_WRITES", "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES"]
    for name, missing in info["disabled_tools"].items():
        with pytest.raises(ToolError) as exc:
            await server.call_tool(name, {})
        assert all(setting in str(exc.value) for setting in missing)
        assert "FLIGHTY_ALLOW_WRITES=true" not in str(exc.value)
    assert not respx.calls


@pytest.mark.parametrize(
    "flag,visible,hidden",
    [
        ("allow_destructive_writes", "delete_flight", "delete_account"),
        ("allow_account_writes", "register_device", "remove_profile_avatar"),
        ("allow_social_writes", "create_friend_invite", "register_device"),
        ("allow_telemetry", "submit_attribution", "create_share_link"),
        ("allow_account_deletion", "delete_account", "delete_flight"),
    ],
)
async def test_opt_ins_are_independent(flag: str, visible: str, hidden: str) -> None:
    server = create_server(FlightyClient(replace(Settings(), **{flag: True})))
    names = {tool.name for tool in await server.list_tools()}
    assert visible in names and hidden not in names


async def test_read_only_overrides_all_opt_ins(writer: FlightyClient) -> None:
    settings = replace(writer.settings, allow_writes=False, allow_account_deletion=True)
    client = FlightyClient(settings)
    server = create_server(client)
    assert all(t.annotations.read_only_hint for t in await server.list_tools())
    with pytest.raises(WritesDisabled, match="FLIGHTY_ALLOW_WRITES=true"):
        await client.apply_changes(
            TOKEN, [{"flightDeleteAction": {"flightId": FLIGHT}}], confirm_destructive=True
        )
    assert not respx.calls
    mock_sync()
    status = (await server.call_tool("sync_account", {})).structured_content
    assert not any(value for key, value in status.items() if key.endswith("_enabled"))


@pytest.mark.parametrize(
    "operation,flag",
    [
        ("accept_friend_invite", "SOCIAL_WRITES"),
        ("create_share_link", "SOCIAL_WRITES"),
        ("request_export", "ACCOUNT_WRITES"),
        ("register_device", "ACCOUNT_WRITES"),
        ("delete_account", "ACCOUNT_DELETION"),
    ],
)
async def test_http_client_checks_permissions_before_request(operation: str, flag: str) -> None:
    with pytest.raises(WritesDisabled, match=f"FLIGHTY_ALLOW_{flag}=true"):
        await FlightyClient().request(operation, TOKEN)
    assert not respx.calls


@pytest.mark.parametrize(
    "change,flag",
    [
        ({"flightDeleteAction": {"flightId": FLIGHT}}, "DESTRUCTIVE_WRITES"),
        ({"deleteManualFlightAction": {"flightId": FLIGHT}}, "DESTRUCTIVE_WRITES"),
        ({"flightDeleteBulkChangeAction": {}}, "DESTRUCTIVE_WRITES"),
        (
            {"whenToLeavePlanChangeAction": {"planId": "p", "operation": "DELETE"}},
            "DESTRUCTIVE_WRITES",
        ),
        ({"whenToLeavePlanChangeAction": {"planId": "p", "operation": 3}}, "DESTRUCTIVE_WRITES"),
        (
            {"connectedFriendRelationshipPermissionTierChangeAction": {"otherUserId": OTHER}},
            "SOCIAL_WRITES",
        ),
        ({"profileUpdateDetailsAction": {"firstName": "Example"}}, "ACCOUNT_WRITES"),
        ({"editPushSettingChangeAction": {}}, "ACCOUNT_WRITES"),
        ({"passportSharedAction": {"year": 2026}}, "ACCOUNT_WRITES"),
    ],
)
async def test_denied_sync_action_blocks_whole_batch_on_both_paths(change: dict, flag: str) -> None:
    client = FlightyClient()
    batch = [{"flightArchiveAction": {"flightId": FLIGHT}}, change]
    with pytest.raises(WritesDisabled, match=f"FLIGHTY_ALLOW_{flag}=true"):
        await client.apply_changes(TOKEN, batch, confirm_destructive=True)
    with pytest.raises(WritesDisabled, match=f"FLIGHTY_ALLOW_{flag}=true"):
        await client.request(
            "apply_changes", TOKEN, payload={"changes": batch}, confirm_destructive=True
        )
    assert not respx.calls


async def test_mixed_batch_identifies_all_missing_flags() -> None:
    with pytest.raises(ToolError) as exc:
        await create_server().call_tool(
            "apply_changes",
            {
                "changes": [
                    {"profileRemoveAvatarAction": {}},
                    {"connectedFriendRelationshipRevokeChangeAction": {"otherUserId": OTHER}},
                ]
            },
        )
    for flag in ("DESTRUCTIVE_WRITES", "ACCOUNT_WRITES", "SOCIAL_WRITES"):
        assert f"FLIGHTY_ALLOW_{flag}=true" in str(exc.value)
    assert not respx.calls


async def test_default_allows_preferences_and_non_deleting_plan_changes() -> None:
    route = respx.post(SYNC).respond(200)
    server = create_server()
    await server.call_tool(
        "change_friend_setting", {"friend_user_id": OTHER, "action": "reset_push"}
    )
    await server.call_tool("change_when_to_leave_plan", {"plan_id": "p", "operation": "DISABLE"})
    with pytest.raises(ToolError, match="FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true"):
        await server.call_tool(
            "change_when_to_leave_plan",
            {
                "plan_id": "p",
                "operation": "DELETE",
                "confirm_destructive": True,
            },
        )
    assert route.call_count == 2


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("change_when_to_leave_plan", {"plan_id": "p", "operation": "DELETE"}),
        ("apply_changes", {"changes": [{"flightDeleteAction": {"flightId": FLIGHT}}]}),
    ],
)
async def test_read_only_mixed_tools_report_both_missing_flags(
    client: FlightyClient, tool: str, arguments: dict
) -> None:
    with pytest.raises(ToolError) as exc:
        await create_server(client).call_tool(tool, arguments)
    assert "FLIGHTY_ALLOW_WRITES=true" in str(exc.value)
    assert "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true" in str(exc.value)
    assert not respx.calls
