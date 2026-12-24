"""Flighty 4.12.7 wire fixtures and read-only views."""

from __future__ import annotations

import pytest
import respx

from flighty_mcp import proto
from flighty_mcp.client import FlightyClient
from flighty_mcp.config import API_BASE
from flighty_mcp.errors import FlightyError
from flighty_mcp.server import create_server

from .conftest import FLIGHT, OWNER, SECOND_FLIGHT, flight_record, mock_sync, sync_body
from .test_friends import ALEX, relation

CONNECTIVITY = "RemoteFlightConnectivity"
CMS = "CMSFlightListAdGroupProto"


@pytest.mark.parametrize(
    "wire,information",
    [
        ("4200", {}),
        ("42021802", {"reason": "NO_PREDICTION_YET"}),
        (
            "420e0801100118012201582a03414243",
            {
                "provider": "REMOTE_CONNECTIVITY_PROVIDER_STARLINK",
                "qualityTier": "REMOTE_CONNECTIVITY_QUALITY_TIER_HIGH_SPEED",
                "reason": "NO_DETECTION_ON_TYPE",
                "operatingAirlineId": "X",
                "aircraftTypeCode": "ABC",
            },
        ),
        (
            "4206100022002a00",
            {
                "qualityTier": "REMOTE_CONNECTIVITY_QUALITY_TIER_UNSPECIFIED",
                "operatingAirlineId": "",
                "aircraftTypeCode": "",
            },
        ),
    ],
)
def test_information_wire(wire: str, information: dict) -> None:
    data = bytes.fromhex(wire)
    message = proto.parse(CONNECTIVITY, data)
    assert message.WhichOneof("state") == "information"
    assert not proto.unknown_fields_present(message)
    assert proto.as_dict(message) == {"information": information}
    assert proto.encode(CONNECTIVITY, {"information": information}) == data


@pytest.mark.parametrize("other", ["predicted", "assignedAircraft"])
def test_information_is_exclusive(other: str) -> None:
    with pytest.raises(FlightyError, match="oneofs"):
        proto.encode(CONNECTIVITY, {other: {}, "information": {}})


@pytest.mark.parametrize("reason", ["NO_DETECTION_ON_TYPE", "NO_PREDICTION_YET", "UNSPECIFIED"])
async def test_information_in_both_flight_lists(client: FlightyClient, reason: str) -> None:
    records = [{"flightId": FLIGHT, "information": {"reason": reason}}, {"flightId": SECOND_FLIGHT}]
    mock_sync(
        sync_body(
            [flight_record(), flight_record(ALEX), flight_record(flight_id=SECOND_FLIGHT)],
            extra=[
                relation(ALEX, OWNER, senderFirstName="Alex"),
                *[{"remoteFlightConnectivity": record} for record in records],
            ],
        )
    )
    server = create_server(client)
    own = (await server.call_tool("list_flights", {})).structured_content
    shared = (await server.call_tool("list_friend_flights", {"friend": ALEX})).structured_content
    for view in (own, shared):
        assert view["flights"][0]["flight_connectivity"] == records[0]
    assert own["flights"][1]["flight_connectivity"] == records[1]
    raw = await server.call_tool("get_account_records", {"kind": "remoteFlightConnectivity"})
    expected = {} if reason == "UNSPECIFIED" else {"reason": reason}
    assert raw.structured_content["records"][0]["information"] == expected
    assert len(respx.calls) == 1


async def test_asset_metadata_and_schema_discovery(client: FlightyClient) -> None:
    respx.get(API_BASE + "/v1/static_assets").respond(
        200,
        content=b"\x0a\x1b\x08\x08\x12\x17https://example.invalid",
        headers={"Content-Type": "application/x-protobuf"},
    )
    server = create_server(client)
    result = (await server.call_tool("get_static_assets", {})).structured_content
    assert result["meta"]["unknown_fields_present"] is False
    assert result["data"]["assets"] == [
        {"kind": "FLIGHT_LIST_AD_GROUP", "downloadUrl": "https://example.invalid"}
    ]
    for name in [CMS, CMS + ".Group", CMS + ".Ad", CONNECTIVITY + ".Information"]:
        schema = await server.call_tool("get_schema", {"name": name})
        assert schema.structured_content["fields"] == proto.SCHEMA[name]["fields"]
    assert len(respx.calls) == 1


def test_banner_groups_wire() -> None:
    # Timestamp, free group with two ads, explicitly empty comp group.
    wire = bytes.fromhex(
        "0a020801 121d 080a 1214 0a0161 120154 1a0142 2200 29000000000000e83f 12030a0162 1a00"
    )
    payload = {
        "timestamp": "1970-01-01T00:00:01Z",
        "free": {
            "adLoad": 10,
            "ads": [
                {"adId": "a", "title": "T", "body": "B", "paywallStartScreen": "", "weight": 0.75},
                {"adId": "b"},
            ],
        },
        "comp": {},
    }
    assert proto.decode(CMS, wire) == payload
    assert proto.encode(CMS, payload) == wire
