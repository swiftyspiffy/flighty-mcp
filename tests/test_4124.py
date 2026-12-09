"""Flighty 4.12.4 regression cases: independent wire bytes and intercepted HTTP only."""

from __future__ import annotations

import time
from collections.abc import Iterator

import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError

from flighty_mcp import proto
from flighty_mcp.client import FlightyClient
from flighty_mcp.config import API_BASE, USER_AGENT
from flighty_mcp.errors import FlightyError
from flighty_mcp.server import create_server

from .conftest import FLIGHT, SYNC, TOKEN, mock_sync, sync_body

REPORT = "SyncChangeRequestProto.InFlightConnectivityReportAction"
PROTOBUF = {"Content-Type": "application/x-protobuf"}


def test_user_agent_matches_4124_build() -> None:
    assert USER_AGENT == "Flighty 4.12.4 (4909) com.flightyapp.flighty"


# --- X-Flighty-Sent-At: every POST /v1/sync/full, and nothing else ---------------------


def clock(*values: str) -> Iterator[str]:
    yield from values


async def test_every_bodyless_sync_page_gets_its_own_sent_at(
    client: FlightyClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    stamps = clock("1000", "2000")
    monkeypatch.setattr("flighty_mcp.client.sent_at", lambda: next(stamps))
    second = respx.post(SYNC, params={"cursor": "two"}).respond(
        200, content=sync_body(), headers=PROTOBUF
    )
    first = respx.post(SYNC).respond(
        200, content=sync_body(more=True, cursor="/v1/sync/full?cursor=two"), headers=PROTOBUF
    )
    snapshot = await client.snapshot(TOKEN)
    assert snapshot.pages == 2
    assert first.calls[0].request.headers["X-Flighty-Sent-At"] == "1000"
    assert second.calls[0].request.headers["X-Flighty-Sent-At"] == "2000"
    assert all(call.request.content == b"" for call in respx.calls)


async def test_sent_at_is_current_unix_milliseconds(client: FlightyClient) -> None:
    route = mock_sync()
    before = int(time.time() * 1000)
    await client.snapshot(TOKEN)
    after = int(time.time() * 1000)
    value = route.calls[0].request.headers["X-Flighty-Sent-At"]
    assert value.isdecimal() and len(value) == 13
    assert before <= int(value) <= after


async def test_change_batches_are_stamped(
    writer: FlightyClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("flighty_mcp.client.sent_at", lambda: "4102444800000")
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    await writer.apply_changes(
        TOKEN, [{"userFlightNoteUploadChangeAction": {"flightId": FLIGHT, "note": "x"}}]
    )
    request = route.calls[0].request
    assert request.content
    assert request.headers["X-Flighty-Sent-At"] == "4102444800000"


@pytest.mark.parametrize(
    "operation,method,url,kwargs",
    [
        (
            "poll_flight",
            "POST",
            f"{API_BASE}/v1/sync/content/flight/{FLIGHT}",
            {"path": {"flight_id": FLIGHT}},
        ),
        ("get_flight", "GET", f"{API_BASE}/v1/flight/{FLIGHT}", {"path": {"flight_id": FLIGHT}}),
        (
            "search_flights",
            "POST",
            f"{API_BASE}/v1/search",
            {"payload": {"departureDate": "2099-01-01"}},
        ),
        ("get_radar_layers", "GET", f"{API_BASE}/v1/radar/layers", {}),
        (
            "subscribe_flight",
            "POST",
            f"{API_BASE}/v1/flight/{FLIGHT}/subscribe",
            {"path": {"flight_id": FLIGHT}, "params": {"is_passenger": "false"}},
        ),
    ],
)
async def test_other_operations_do_not_send_sent_at(
    writer: FlightyClient, operation: str, method: str, url: str, kwargs: dict
) -> None:
    route = respx.route(method=method, url__startswith=url).respond(
        200, content=b"", headers=PROTOBUF
    )
    await writer.request(operation, TOKEN, **kwargs)
    assert route.called
    assert "X-Flighty-Sent-At" not in route.calls[0].request.headers


async def test_callers_cannot_supply_or_override_sent_at(client: FlightyClient) -> None:
    with pytest.raises(FlightyError, match="header override"):
        await client.request(
            "poll_flight",
            TOKEN,
            path={"flight_id": FLIGHT},
            headers={"X-Flighty-Sent-At": "0"},
        )
    assert not respx.calls


# --- In-flight connectivity report: decodable, never submitted -------------------------


def test_report_action_wire_is_tag_48() -> None:
    # Field 48, length-delimited -> key varint 0x82 0x03; body: field 1 "r".
    payload = {"inFlightConnectivityReportAction": {"reportId": "r"}}
    wire = bytes.fromhex("8203030a0172")
    assert proto.encode("SyncChangeRequestProto", payload) == wire
    assert proto.decode("SyncChangeRequestProto", wire) == payload


@pytest.mark.parametrize(
    "name,payload,wire",
    [
        # atMs=5 (int64), ping oneof (field 5) with outcome REPLY at field 7 and rttMs 42.
        (
            f"{REPORT}.Reading",
            {"atMs": "5", "ping": {"outcome": "REPLY", "rttMs": 42}},
            "08052a043801402a",
        ),
        # Explicit presence: optional uint32 zero survives encoding.
        (f"{REPORT}.Reading", {"pathNumber": 0}, "4800"),
        # Request skips field 4; answeredBy is field 15.
        (
            f"{REPORT}.Reading.Request",
            {"httpProtocol": "HTTP_3", "answeredBy": "CLOUDFLARE_EDGE"},
            "28037802",
        ),
        # Counters skips fields 5 and 6.
        (f"{REPORT}.Counters", {"readingsDropped": 3}, "3803"),
        (f"{REPORT}.Flight", {"flightId": "f", "status": "IN_AIR"}, "0a01661802"),
    ],
)
def test_report_messages_match_independent_wire(name: str, payload: dict, wire: str) -> None:
    assert proto.encode(name, payload) == bytes.fromhex(wire)
    assert proto.decode(name, bytes.fromhex(wire)) == payload


def test_reading_kind_is_a_oneof() -> None:
    with pytest.raises(FlightyError):
        proto.encode(f"{REPORT}.Reading", {"ping": {}, "wifi": {"ssid": "x"}})


def test_report_contract_is_discoverable() -> None:
    change = next(
        f
        for f in proto.SCHEMA["SyncChangeRequestProto"]["fields"]
        if f["json_name"] == "inFlightConnectivityReportAction"
    )
    assert change["number"] == 48 and change["oneof"] == "change" and change["type"] == REPORT
    described = proto.describe(REPORT)
    assert [f["json_name"] for f in described["fields"]][:3] == ["reportId", "flights", "startedAt"]
    assert proto.describe("InFlightConnectivity")["count"] == 23


@pytest.mark.parametrize(
    "changes",
    [
        [{"inFlightConnectivityReportAction": {"reportId": "r"}}],
        # One refused action blocks the whole batch.
        [
            {"userFlightNoteUploadChangeAction": {"flightId": FLIGHT, "note": "x"}},
            {"inFlightConnectivityReportAction": {}},
        ],
    ],
)
async def test_report_action_is_refused_before_any_request(
    writer: FlightyClient, changes: list
) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    with pytest.raises(FlightyError, match="telemetry"):
        await writer.apply_changes(TOKEN, changes, confirm_destructive=True)
    assert not route.called


async def test_report_action_is_refused_at_mcp_boundary(writer: FlightyClient) -> None:
    route = respx.post(SYNC).respond(200, content=b"", headers=PROTOBUF)
    server = create_server(writer)
    with pytest.raises(ToolError, match="telemetry"):
        await server.call_tool(
            "apply_changes",
            {
                "changes": [{"inFlightConnectivityReportAction": {"reportId": "r"}}],
                "confirm_destructive": True,
            },
        )
    assert not route.called
    schema = await server.call_tool("get_schema", {"name": REPORT})
    assert schema.structured_content["name"] == REPORT
