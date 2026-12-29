"""Tool selection, permission filtering and local guidance for cached calls."""

from dataclasses import replace

import pytest
import respx

from flighty_mcp.client import FlightyClient
from flighty_mcp.config import Settings
from flighty_mcp.errors import FlightyError
from flighty_mcp.server import create_server
from flighty_mcp.tool_groups import TOOL_GROUPS

HELPERS = {"get_schema", "get_endpoint_catalog"}


@pytest.mark.parametrize(
    "value", ["", " ", "flights,", "unknown", "flights,unknown", "all,friends"]
)
def test_invalid_selection_rejected(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("FLIGHTY_TOOL_GROUPS", value)
    with pytest.raises(FlightyError, match="FLIGHTY_TOOL_GROUPS.*flights"):
        create_server()


async def test_all_is_the_default_and_every_tool_is_classified(
    monkeypatch: pytest.MonkeyPatch, writer: FlightyClient
) -> None:
    assert Settings.from_env().tool_groups == ("all",)
    monkeypatch.setenv("FLIGHTY_TOOL_GROUPS", "all")
    assert Settings.from_env() == Settings()
    settings = replace(writer.settings, allow_account_deletion=True)
    tools = await create_server(FlightyClient(settings)).list_tools()
    grouped = {name for names in TOOL_GROUPS.values() for name in names}
    assert grouped.isdisjoint(HELPERS)
    assert grouped | HELPERS == {tool.name for tool in tools}


@pytest.mark.parametrize("group", TOOL_GROUPS)
async def test_group_exposes_only_its_permitted_members(group: str) -> None:
    for settings in (Settings(), Settings(allow_writes=False)):
        allowed = {tool.name for tool in await create_server(FlightyClient(settings)).list_tools()}
        selected = replace(settings, tool_groups=(group,))
        tools = await create_server(FlightyClient(selected)).list_tools()
        assert {t.name for t in tools} == HELPERS | (allowed & set(TOOL_GROUPS[group]))


async def test_flights_only_keeps_lookups_and_local_help(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLIGHTY_TOOL_GROUPS", "flights")
    monkeypatch.setenv("FLIGHTY_ALLOW_WRITES", "false")
    tools = await create_server().list_tools()
    assert {t.name for t in tools} == HELPERS | {
        "list_flights",
        "search_flights",
        "get_flight",
        "poll_flight",
        "search_airlines",
        "search_airports",
        "search_metro_areas",
    }


async def test_shared_lookups_and_permissions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLIGHTY_TOOL_GROUPS", " Flights, airports, Management,flights ")
    server = create_server()
    names = [t.name for t in await server.list_tools()]
    assert names.count("search_airports") == names.count("list_flights") == 1
    assert {"get_flight", "get_airport_board", "subscribe_flight"} <= set(names)
    assert "delete_flight" not in names
    assert "FLIGHTY_TOOL_GROUPS=flights,airports,management" in server.instructions
    with pytest.raises(FlightyError, match="FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true"):
        await server.call_tool("delete_flight", {})
    assert not respx.calls


async def test_cached_calls_explain_groups_and_flags_without_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FLIGHTY_TOKEN")
    monkeypatch.setenv("FLIGHTY_TOOL_GROUPS", "flights,airports")
    monkeypatch.setenv("FLIGHTY_ALLOW_WRITES", "false")
    server = create_server()
    info = (await server.call_tool("get_endpoint_catalog", {})).structured_content
    assert list(info["tool_groups"]["selected"]) == ["flights", "airports"]
    assert "list_friend_flights" in info["tool_groups"]["available"]["friends"]
    disabled = info["disabled_tools"]
    assert disabled["list_friend_flights"] == ["FLIGHTY_TOOL_GROUPS=flights,airports,friends"]
    assert disabled["delete_flight"] == [
        "FLIGHTY_TOOL_GROUPS=flights,airports,management",
        "FLIGHTY_ALLOW_WRITES=true",
        "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true",
    ]
    for name in (
        "list_friend_flights",
        "delete_flight",
        "apply_changes",
        "change_when_to_leave_plan",
    ):
        with pytest.raises(FlightyError) as exc:
            await server.call_tool(name, {})
        message = str(exc.value)
        assert all(setting in message for setting in disabled[name])
        assert "restart" in message and "refresh" in message and "server owner" in message
    assert not respx.calls
