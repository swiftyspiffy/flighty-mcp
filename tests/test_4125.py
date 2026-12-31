"""Flighty 4.12.5 contracts, captured requests and synthetic account views."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError

from flighty_mcp import proto
from flighty_mcp.capabilities import client_capabilities
from flighty_mcp.client import FlightyClient
from flighty_mcp.config import API_BASE, APP_CONTRACT, SCHEMA_VERSION, USER_AGENT, Settings
from flighty_mcp.errors import FlightyError, TelemetryDisabled
from flighty_mcp.server import create_server

from .conftest import (
    AIRLINE,
    FLIGHT,
    OTHER,
    OWNER,
    SECOND_FLIGHT,
    SYNC,
    TOKEN,
    flight_record,
    mock_sync,
    sync_body,
)
from .test_412 import CAPABILITY_WIRE
from .test_friends import ALEX, SAM, relation

REPORT = "SyncChangeRequestProto.InFlightConnectivityReportAction"
READING = REPORT + ".Reading"
RESET_PUSH = "connectedFriendPushSettingResetAction"
RESET_LIVE = "connectedFriendLiveActivitySettingResetAction"
CHANGE_LIVE = "connectedFriendLiveActivitySettingChangeAction"
LIVE = "remoteConnectedFriendLiveActivitySetting"
CONNECTIVITY = "remoteFlightConnectivity"
PROTOBUF = {"Content-Type": "application/x-protobuf"}
FORECAST = {
    "snapshotId": "sample",
    "calculatedAt": "2099-01-01T01:00:00Z",
    "expiresAt": "2099-01-02T01:00:00Z",
    "periods": [
        {"period": "DAYS_7", "rating": {"early": 2, "ontime": 3, "late15": 1}},
        {"period": "DAYS_30", "rating": {"late30": 4, "late45": 2, "delayMean": 10}},
        {"period": "DAYS_60", "rating": {"cancelled": 1, "diverted": 1}},
    ],
}
PREDICTION = {
    "flightId": FLIGHT,
    "manifestVersion": "9007199254740993",
    "lookbackDays": 30,
    "predicted": {
        "provider": "REMOTE_CONNECTIVITY_PROVIDER_STARLINK",
        "qualityTier": "REMOTE_CONNECTIVITY_QUALITY_TIER_HIGH_SPEED",
        "predictedPercent": 75,
        "basis": "REMOTE_CONNECTIVITY_PREDICTION_BASIS_ROUTE",
        "sampleFlightCount": 4,
        "equippedSampleCount": 3,
        "confirmedTailCount": 1,
        "totalObservedTailCount": 2,
    },
}
ASSIGNED = {
    "flightId": FLIGHT,
    "assignedAircraft": {
        "provider": "REMOTE_CONNECTIVITY_PROVIDER_STARLINK",
        "status": "YES",
        "tailNumber": "TEST",
        "observedFlightCount": 5,
        "confirmedFlightCount": 4,
    },
}


async def test_schema_support_line_tracks_runtime(client: FlightyClient) -> None:
    assert APP_CONTRACT == "4.12.8 (4932)"
    assert USER_AGENT == "Flighty 4.12.8 (4932) com.flightyapp.flighty"
    version, build = APP_CONTRACT.split()
    assert version == SCHEMA_VERSION
    root = Path(__file__).resolve().parents[1]
    archive = root / "schemas" / "flighty" / f"{version}-{build[1:-1]}"
    metadata = json.loads((archive / "metadata.json").read_text())
    assert metadata["flighty_version"] == version
    assert metadata["flighty_build"] == int(build[1:-1])
    assert json.loads((archive / "schema.json").read_text()) == proto.SCHEMA
    readme = (root / "README.md").read_text()
    assert [s for s in readme.splitlines() if "Schema Support:" in s] == [
        f"**Schema Support:** Flighty {version} (build {build[1:-1]})"
    ]
    server = create_server(client)
    result = await server.call_tool("get_endpoint_catalog", {})
    assert result.structured_content["app_contract"] == APP_CONTRACT
    assert "FLIGHT_CONNECTIVITY" not in client_capabilities()["features"]
    assert len(proto.SCHEMA["SyncResponseData"]["fields"]) == 29
    assert len(proto.describe("Forecast")["matches"]) == 11
    assert not respx.calls


# Constructed from tags and scalar encodings, independently of the runtime descriptors.
@pytest.mark.parametrize(
    "name,payload,wire",
    [
        ("ClientCapabilitiesProto", {"features": ["FLIGHT_CONNECTIVITY"]}, "120104"),
        ("RemoteFlight", {"arrivalForecast": {"snapshotId": "s"}}, "b201030a0173"),
        ("ForecastObservationProto", {"bucket": "EARLY", "arrivalDelayMinutes": -8}, "1801200f"),
        ("ForecastObservationProto", {"arrivalDelayMinutes": 0}, "2000"),
        ("ArrivalForecastUpdateProto", {"clear": False}, "1800"),
        ("ArrivalForecastUpdateProto", {"forecast": {}}, "1200"),
        ("RemoteFlightConnectivity", {"assignedAircraft": {"status": "NO"}}, "2a021802"),
        (
            "RemoteFlightConnectivity",
            {"predicted": {"predictedPercent": 75, "sampleFlightCount": 0}},
            "3204184b2800",
        ),
        ("SyncResponseData", {LIVE: {"followedUserId": "u", "enabled": True}}, "e201051a01752001"),
        ("SyncResponseData", {CONNECTIVITY: {"flightId": "f"}}, "ea01030a0166"),
        ("SyncChangeRequestProto", {RESET_PUSH: {"followedUserId": "u"}}, "9203030a0175"),
        ("SyncChangeRequestProto", {RESET_LIVE: {"followedUserId": "u"}}, "9a03030a0175"),
        (
            "SyncChangeRequestProto",
            {CHANGE_LIVE: {"followedUserId": "u", "enabled": True}},
            "aa03050a01751001",
        ),
        (REPORT + ".Counters", {"dnsProbesAttempted": 1, "dnsProbesSucceeded": 0}, "68017000"),
        (
            READING,
            {"dnsProbe": {"outcome": "ERROR", "rttMs": 0, "errorCode": -1}},
            "5206080610001801",
        ),
        (READING + ".Connection", {"unsatisfiedReason": "VPN_INACTIVE"}, "980105"),
        (READING + ".Ping", {"errorCode": -2, "ttl": 64}, "50035840"),
        (
            READING + ".Request",
            {"errorCode": -1, "streamErrorDomain": 2, "streamErrorCode": -3},
            "7001880104900105",
        ),
        (
            READING + ".Request",
            {
                "plainResponseKind": "HTML_META_REFRESH",
                "clientPrefix": "p",
                "edgeTcpRttMs": 0,
                "edgeQuicRttMs": 17,
            },
            "b80103c2010170c80100d00111",
        ),
    ],
)
def test_wire_contract(name: str, payload: dict, wire: str) -> None:
    assert proto.encode(name, payload) == bytes.fromhex(wire)
    assert proto.decode(name, bytes.fromhex(wire)) == payload


@pytest.mark.parametrize(
    "name,payload",
    [
        ("RemoteFlightConnectivity", {"predicted": {}, "assignedAircraft": {}}),
        ("ArrivalForecastUpdateProto", {"clear": False, "forecast": {}}),
        ("SyncResponseData", {LIVE: {}, CONNECTIVITY: {}}),
        (READING, {"dnsProbe": {}, "ping": {}}),
        ("SyncChangeRequestProto", {RESET_LIVE: {}, RESET_PUSH: {}}),
    ],
)
def test_exclusive_alternatives(name: str, payload: dict) -> None:
    with pytest.raises(FlightyError):
        proto.encode(name, payload)


def test_detail_and_snapshot_schemas() -> None:
    observation = {
        "flightId": FLIGHT,
        "scheduledDeparture": "2099-01-02T20:00:00Z",
        "bucket": "EARLY",
        "arrivalDelayMinutes": -7,
    }
    sample = {
        "flightId": FLIGHT,
        "marketingAirlineId": AIRLINE,
        "status": "YES",
        "aircraftTypeCode": "TEST",
    }
    for name, payload in [
        (
            "ArrivalForecastSnapshotProto",
            {
                "forecast": FORECAST,
                "departureTimeNanos": "18000000000000000000",
                "observations": [observation],
            },
        ),
        (
            "RemoteArrivalForecastFlightsResponse",
            {
                "flightId": FLIGHT,
                "forecast": FORECAST,
                "status": "READY",
                "period": "DAYS_7",
                "total": 2,
                "nextPageToken": "next",
                "flights": [{"flight": {"id": FLIGHT}, "observation": observation}],
            },
        ),
        (
            "RemoteFlightConnectivityDetailResponse",
            {
                "flightId": FLIGHT,
                "recentFlights": [sample],
                "assignedAircraft": {"lastFlight": sample, "lastConfirmed": "2099-01-02T20:00:00Z"},
                "lookbackDays": 0,
                "confirmedTailCount": 0,
            },
        ),
    ]:
        assert proto.decode(name, proto.encode(name, payload)) == payload


@pytest.mark.parametrize(
    "tool,method,path,arguments,wire",
    [
        (
            "search_flights",
            "POST",
            "/v1/search",
            {"departure_date": "2099-01-02", "airline_id": AIRLINE, "flight_number": "123"},
            "120e1a0c0a016612070a016642021802",
        ),
        (
            "get_flight",
            "GET",
            f"/v1/flight/{FLIGHT}",
            {"flight_id": FLIGHT},
            "320c0a016612070a016642021802",
        ),
        (
            "subscribe_shared_flights",
            "POST",
            "/v1/flight/sharing/example/subscribe",
            {"path": {"share_id": "example"}},
            "220c0a016612070a016642021802",
        ),
        (
            "subscribe_flight",
            "POST",
            f"/v1/flight/{FLIGHT}/subscribe",
            {"flight_id": FLIGHT},
            "22070a016642021802",
        ),
        (
            "subscribe_random_flight",
            "POST",
            "/v1/flight/random/subscribe",
            {},
            "22070a016642021802",
        ),
        (
            "poll_flight",
            "POST",
            f"/v1/sync/content/flight/{FLIGHT}",
            {"flight_id": FLIGHT},
            "120aea01070a016642021802",
        ),
    ],
)
async def test_connectivity_in_each_reply(
    writer: FlightyClient, tool: str, method: str, path: str, arguments: dict, wire: str
) -> None:
    route = respx.route(method=method, url__startswith=API_BASE + path).respond(
        200, content=bytes.fromhex(wire), headers=PROTOBUF
    )
    reply = (await create_server(writer).call_tool(tool, arguments)).structured_content
    assert route.call_count == 1
    assert reply["meta"]["unknown_fields_present"] is False
    assert reply["meta"]["schema_version"] == "4.12.8"
    record = {"flightId": "f", "information": {"reason": "NO_PREDICTION_YET"}}
    if tool == "poll_flight":
        assert reply["data"] == {"data": [{CONNECTIVITY: record}]}
    else:
        data = reply["data"]["response"] if tool == "search_flights" else reply["data"]
        assert data["flightConnectivity"] == (
            record if tool in {"subscribe_flight", "subscribe_random_flight"} else {"f": record}
        )


async def test_connectivity_opt_in_is_limited_to_two_read_tools(client: FlightyClient) -> None:
    tools = await create_server(client).list_tools()
    options = {
        tool.name: tool.input_schema["properties"]["include_connectivity"]
        for tool in tools
        if "include_connectivity" in tool.input_schema.get("properties", {})
    }
    assert set(options) == {"get_flight", "search_flights"}
    for option in options.values():
        assert option["type"] == "boolean" and option["default"] is False
    with pytest.raises(FlightyError, match="include_connectivity"):
        await client.request("sync_account", TOKEN, include_connectivity=True)
    assert not respx.calls


@pytest.mark.parametrize(
    "tool,method,path,arguments,wire",
    [
        (
            "get_flight",
            "GET",
            f"/v1/flight/{FLIGHT}",
            {"flight_id": FLIGHT},
            "32080a016612030a0166",
        ),
        (
            "search_flights",
            "POST",
            "/v1/search",
            {"departure_date": "2099-01-02", "airline_id": AIRLINE, "flight_number": "123"},
            "120a1a080a016612030a0166",
        ),
    ],
)
async def test_connectivity_is_per_request(
    tool: str, method: str, path: str, arguments: dict, wire: str
) -> None:
    server = create_server(FlightyClient(Settings(allow_writes=False, allow_telemetry=False)))
    route = respx.route(method=method, url=API_BASE + path).respond(
        200, content=bytes.fromhex(wire), headers=PROTOBUF
    )
    # Field 2 is a packed enum. Only its length and the appended feature 4 change.
    opted_in = CAPABILITY_WIRE[:-4] + b"\x04\x01\x02\x03\x04"
    for option in ({}, {"include_connectivity": True}, {}, {"include_connectivity": False}):
        reply = (await server.call_tool(tool, {**arguments, **option})).structured_content
        data = reply["data"]["response"] if tool == "search_flights" else reply["data"]
        assert data["flightConnectivity"] == {"f": {"flightId": "f"}}
        request = route.calls[-1].request
        expected = opted_in if option.get("include_connectivity") else CAPABILITY_WIRE
        header = request.headers["X-Flighty-Client-Capabilities"]
        assert header == base64.urlsafe_b64encode(expected).decode().rstrip("=")
        assert request.content == route.calls[0].request.content
        assert not request.url.query
    assert route.call_count == len(respx.calls) == 4


async def test_flight_and_friend_views_join_data_after_pagination(client: FlightyClient) -> None:
    mine = flight_record()
    mine["flight"]["arrivalForecast"] = FORECAST
    shared = flight_record(ALEX)
    shared["flight"]["arrivalForecast"] = FORECAST
    live = {"id": "pref", "userId": OWNER, "followedUserId": ALEX, "isDefault": True}
    first = sync_body(
        [mine, shared, flight_record(ALEX, SECOND_FLIGHT), flight_record(SAM)],
        more=True,
        cursor="?page=2",
        extra=[
            relation(ALEX, OWNER, senderFirstName="Alex"),
            relation(SAM, OWNER, hiding=True),
            {LIVE: live},
            {LIVE: {**live, "userId": OTHER, "enabled": True}},
            {LIVE: {**live, "id": "old", "enabled": True, "deleted": "2099-01-01T00:00:00Z"}},
            {CONNECTIVITY: {**ASSIGNED, "updated": "2099-01-01T00:00:00Z"}},
            {CONNECTIVITY: {**ASSIGNED, "flightId": SECOND_FLIGHT}},
        ],
    )
    current = {**PREDICTION, "updated": "2099-01-02T00:00:00Z"}
    second = sync_body(
        [],
        extra=[
            {CONNECTIVITY: current},
            {CONNECTIVITY: {"flightId": SECOND_FLIGHT, "deleted": "2099-01-02T00:00:00Z"}},
            {"remoteUserManualFlight": {"id": FLIGHT, "userId": OWNER, "flightNumber": "321"}},
        ],
    )
    respx.post(SYNC, params={"page": "2"}).respond(200, content=second, headers=PROTOBUF)
    mock_sync(first)
    server = create_server(client)
    own = (await server.call_tool("list_flights", {})).structured_content
    assert own["cache"]["schema_unknown_fields_present"] is False
    assert own["total"] == 2
    regular, manual = own["flights"]
    assert manual["manual"] and "flight_connectivity" not in manual
    friends = (await server.call_tool("list_friends", {})).structured_content["friends"]
    by_id = {f["user_id"]: f for f in friends}
    assert by_id[ALEX]["live_activity"] == {"enabled": False, "uses_general_preference": True}
    assert "live_activity" not in by_id[SAM]
    listed = (await server.call_tool("list_friend_flights", {"friend": ALEX})).structured_content
    assert listed["friend"]["live_activity"] == by_id[ALEX]["live_activity"]
    assert listed["total"] == 2
    shared_view, other = listed["flights"]
    assert "flight_connectivity" not in other and "arrival_forecast" not in other
    for item in (regular, shared_view):
        assert item["arrival_forecast"] == FORECAST
        assert item["arrival_forecast_expired"] is False
        assert item["flight_connectivity"] == current
    for kind, expected in [(LIVE, live), (CONNECTIVITY, current)]:
        result = await server.call_tool("get_account_records", {"kind": kind})
        assert result.structured_content["records"] == [expected]
        resource = list(await server.read_resource(f"flighty://account/{kind}"))
        assert json.loads(resource[0].content)["records"] == [expected]
    assert len(respx.calls) == 2
    assert all(call.request.content == b"" for call in respx.calls)


async def test_expired_forecasts_and_default_connectivity_values(client: FlightyClient) -> None:
    first = flight_record()
    first["flight"]["arrivalForecast"] = {"expiresAt": "2000-01-02T00:00:00Z"}
    entries = [
        {"flightId": FLIGHT, "assignedAircraft": {"tailNumber": "TEST"}},
        {"flightId": SECOND_FLIGHT, "predicted": {}},
    ]
    mock_sync(
        sync_body(
            [first, flight_record(flight_id=SECOND_FLIGHT)],
            extra=[{CONNECTIVITY: record} for record in entries],
        )
    )
    server = create_server(client)
    result = await server.call_tool("list_flights", {})
    assigned, prediction = result.structured_content["flights"]
    assert assigned["arrival_forecast_expired"] is True
    assert assigned["flight_connectivity"]["assignedAircraft"]["status"] == "UNKNOWN"
    assert "arrival_forecast_expired" not in prediction
    assert prediction["flight_connectivity"]["predicted"]["predictedPercent"] == 0
    raw = await server.call_tool("get_account_records", {"kind": CONNECTIVITY})
    assert raw.structured_content["records"] == entries


@pytest.mark.parametrize(
    "action,field,extra",
    [
        ("enable_live_activity", CHANGE_LIVE, {"enabled": True}),
        # False is the proto3 default. It is absent on the wire, unlike the reset action.
        ("disable_live_activity", CHANGE_LIVE, {}),
        ("reset_live_activity", RESET_LIVE, {}),
        ("reset_push", RESET_PUSH, {}),
    ],
)
async def test_friend_tool_sends_one_scoped_change(
    writer: FlightyClient, action: str, field: str, extra: dict
) -> None:
    route = mock_sync(
        sync_body(
            [],
            extra=[
                {LIVE: {"id": "pref", "userId": OWNER, "followedUserId": ALEX}},
                {CONNECTIVITY: ASSIGNED},
            ],
        )
    )
    server = create_server(writer)
    result = await server.call_tool(
        "change_friend_setting", {"friend_user_id": ALEX, "action": action}
    )
    assert result.structured_content["readback_required"] is True
    counts = result.structured_content["data"]["returned_record_counts"]
    assert counts[LIVE] == counts[CONNECTIVITY] == 1
    assert route.call_count == 1
    sent = proto.decode("SyncRequestProto", route.calls[0].request.content)["changes"]
    assert len(sent) == 1 and set(sent[0]) == {field, "timestamp"}
    assert sent[0][field] == {"followedUserId": ALEX, **extra}


@pytest.mark.parametrize(
    "action,body",
    [
        (RESET_PUSH, {}),
        (RESET_LIVE, {"followedUserId": "unknown"}),
        (RESET_LIVE, {"followedUserId": OWNER}),
        (CHANGE_LIVE, {"followedUserId": ALEX}),
        (CHANGE_LIVE, {"followedUserId": ALEX, "enabled": None}),
        (CHANGE_LIVE, {"followedUserId": ALEX, "enabled": 1}),
        (RESET_PUSH, {"followedUserId": ALEX, "enabled": True}),
    ],
)
async def test_invalid_friend_edits_reject_whole_batch(
    writer: FlightyClient, action: str, body: dict
) -> None:
    with pytest.raises(FlightyError):
        await writer.apply_changes(TOKEN, [{RESET_PUSH: {"followedUserId": ALEX}}, {action: body}])
    assert not respx.calls


async def test_friend_tool_requires_writes_and_a_supported_action(
    client: FlightyClient, writer: FlightyClient
) -> None:
    with pytest.raises(ToolError, match="Writes are disabled"):
        await create_server(client).call_tool(
            "change_friend_setting", {"friend_user_id": ALEX, "action": "reset_push"}
        )
    with pytest.raises(ToolError):
        await create_server(writer).call_tool(
            "change_friend_setting", {"friend_user_id": ALEX, "action": "reset_everything"}
        )
    assert not respx.calls


async def test_dns_report_guard_does_not_disable_connectivity_reads() -> None:
    client = FlightyClient(Settings(allow_writes=True, allow_telemetry=False))
    probe = {
        "inFlightConnectivityReportAction": {"readings": [{"dnsProbe": {"outcome": "TIMEOUT"}}]}
    }
    with pytest.raises(TelemetryDisabled):
        await client.apply_changes(TOKEN, [{RESET_LIVE: {"followedUserId": ALEX}}, probe])
    assert not respx.calls
    mock_sync(sync_body(extra=[{CONNECTIVITY: ASSIGNED}]))
    result = await create_server(client).call_tool("list_flights", {})
    assert result.structured_content["flights"][0]["flight_connectivity"] == ASSIGNED
    assert len(respx.calls) == 1
