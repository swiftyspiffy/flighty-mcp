"""FLIGHTY_ALLOW_TELEMETRY: app telemetry is allowed by default and can be switched off."""

from __future__ import annotations

import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError

from flighty_mcp.client import FlightyClient
from flighty_mcp.config import API_BASE, Settings
from flighty_mcp.endpoints import ENDPOINTS, TELEMETRY_ACTIONS, catalog
from flighty_mcp.errors import FlightyError, TelemetryDisabled
from flighty_mcp.server import create_server

from .conftest import FLIGHT, SYNC, TOKEN, mock_sync

PROTOBUF = {"Content-Type": "application/x-protobuf"}
ATTRIBUTE = API_BASE + "/v1/user/attribute"
TELEMETRY_BODIES = {
    "inFlightConnectivityReportAction": {"reportId": "r"},
    "metricKitRawReportAction": {"content": "{}"},
    "metricKitCompressedReportAction": {"content": "AA=="},
}
# Content a person enters is not telemetry and is unaffected by the switch.
USER_CONTENT = [
    {"userFlightNoteUploadChangeAction": {"flightId": FLIGHT, "note": "x"}},
    {"flightFeedbackReportAction": {"flightId": FLIGHT, "wrongGate": True}},
    {"airportSearchFeedbackAction": {"name": "Example", "additionalComments": "x"}},
    {"howDidYouHearAboutUsSurveyAnswerAction": {"answerId": "a", "primaryAnswer": "web"}},
    {"connectionStepsFeedbackAction": {"connectionId": FLIGHT, "score": 1}},
]


@pytest.fixture
def quiet() -> FlightyClient:
    return FlightyClient(Settings(allow_writes=True, allow_telemetry=False))


def test_classification() -> None:
    assert set(TELEMETRY_BODIES) == TELEMETRY_ACTIONS
    assert {name for name, e in ENDPOINTS.items() if e.telemetry} == {"submit_attribution"}
    listed = catalog()["telemetry"]
    assert listed["setting"] == "FLIGHTY_ALLOW_TELEMETRY"
    assert listed["sync_actions"] == sorted(TELEMETRY_ACTIONS)
    assert listed["operations"] == ["submit_attribution"]
    assert catalog()["operations"]["submit_attribution"]["telemetry"] is True


def test_allowed_by_default_and_env_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings().allow_telemetry
    assert Settings.from_env().allow_telemetry
    for value, expected in (("false", False), ("0", False), ("true", True), ("1", True)):
        monkeypatch.setenv("FLIGHTY_ALLOW_TELEMETRY", value)
        assert Settings.from_env().allow_telemetry is expected
    monkeypatch.setenv("FLIGHTY_ALLOW_TELEMETRY", "off")
    with pytest.raises(FlightyError, match="FLIGHTY_ALLOW_TELEMETRY"):
        Settings.from_env()


def test_switch_is_independent_of_writes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLIGHTY_ALLOW_TELEMETRY", "false")
    settings = Settings.from_env()
    assert settings.allow_writes and not settings.allow_telemetry


@pytest.mark.parametrize("action", sorted(TELEMETRY_BODIES))
async def test_every_telemetry_action_sent_by_default(writer: FlightyClient, action: str) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    await writer.apply_changes(TOKEN, [{action: TELEMETRY_BODIES[action]}])
    assert route.called


@pytest.mark.parametrize("action", sorted(TELEMETRY_BODIES))
async def test_every_telemetry_action_refused_when_disabled(
    quiet: FlightyClient, action: str
) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    with pytest.raises(TelemetryDisabled, match=action):
        await quiet.apply_changes(TOKEN, [{action: TELEMETRY_BODIES[action]}])
    assert not route.called


async def test_mixed_batch_is_refused_whole_when_disabled(quiet: FlightyClient) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    changes = [*USER_CONTENT[:1], {"metricKitRawReportAction": {"content": "{}"}}]
    with pytest.raises(TelemetryDisabled):
        await quiet.apply_changes(TOKEN, changes)
    assert not route.called


@pytest.mark.parametrize("change", USER_CONTENT, ids=lambda c: next(iter(c)))
async def test_user_content_unaffected_when_disabled(quiet: FlightyClient, change: dict) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    await quiet.apply_changes(TOKEN, [change])
    assert route.called


async def test_reads_unaffected_when_disabled(quiet: FlightyClient) -> None:
    route = mock_sync()
    await quiet.snapshot(TOKEN)
    assert route.called


async def test_attribution_endpoint_follows_switch(
    writer: FlightyClient, quiet: FlightyClient
) -> None:
    route = respx.post(ATTRIBUTE).respond(200, content=b"")
    payload = {"token": "synthetic-attribution", "service": "ASA"}
    with pytest.raises(TelemetryDisabled, match="submit_attribution"):
        await quiet.request("submit_attribution", TOKEN, payload=payload)
    assert not route.called
    await writer.request("submit_attribution", TOKEN, payload=payload)
    assert route.called


async def test_writes_disabled_takes_precedence() -> None:
    client = FlightyClient(Settings(allow_writes=False, allow_telemetry=False))
    with pytest.raises(FlightyError, match="Writes are disabled"):
        await client.apply_changes(TOKEN, [{"metricKitRawReportAction": {"content": "{}"}}])
    assert not respx.calls


async def test_mcp_boundary_and_status_reporting(quiet: FlightyClient) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    server = create_server(quiet)
    with pytest.raises(ToolError, match="FLIGHTY_ALLOW_TELEMETRY=false"):
        await server.call_tool(
            "apply_changes", {"changes": [{"inFlightConnectivityReportAction": {}}]}
        )
    with pytest.raises(ToolError, match="Telemetry is disabled"):
        await server.call_tool(
            "submit_attribution", {"payload": {"token": "synthetic", "service": "ASA"}}
        )
    assert not route.called
    mock_sync()
    status = await server.call_tool("sync_account", {})
    assert status.structured_content["telemetry_enabled"] is False
    tools = {tool.name: tool for tool in await server.list_tools()}
    assert "FLIGHTY_ALLOW_TELEMETRY" in (tools["submit_attribution"].description or "")
    assert "FLIGHTY_ALLOW_TELEMETRY" in (tools["apply_changes"].description or "")
