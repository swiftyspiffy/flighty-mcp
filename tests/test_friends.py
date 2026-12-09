"""Flighty Friends: connected friends and the flights they share. Synthetic data only."""

from __future__ import annotations

import json
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from flighty_mcp.client import FlightyClient
from flighty_mcp.errors import FlightyError
from flighty_mcp.server import create_server
from flighty_mcp.service import FlightyService

from .conftest import (
    AIRPORT_A,
    AIRPORT_B,
    FLIGHT,
    OTHER,
    OWNER,
    TOKEN,
    flight_record,
    mock_sync,
    sync_body,
)

ALEX = "40000000-0000-4000-8000-000000000001"
SAM = "40000000-0000-4000-8000-000000000002"
JAMIE = "40000000-0000-4000-8000-000000000003"
ALEXIS = "40000000-0000-4000-8000-000000000004"
PAST = "50000000-0000-4000-8000-000000000001"
MANUAL = "50000000-0000-4000-8000-000000000002"
HIDDEN = "50000000-0000-4000-8000-000000000003"
TRACKED = "50000000-0000-4000-8000-000000000004"
STRANGER_FLIGHT = "50000000-0000-4000-8000-000000000005"
APPLE_ID = "synthetic-apple-identifier"
CLOUD_ID = "synthetic-cloud-identifier"


def relation(
    sender: str, receiver: str, *, hiding: bool = False, delegates: bool = False, **extra: Any
) -> dict[str, Any]:
    return {
        "remoteConnectedFriendRelationship": {
            "id": f"{sender}>{receiver}",
            "senderUserId": sender,
            "receiverUserId": receiver,
            "senderHidingFlights": hiding,
            "delegatesAccess": delegates,
            "delegatedAuthToken": "synthetic-delegated-secret",
            "senderAppleIdentifier": APPLE_ID,
            "receiverCloudIdentifier": CLOUD_ID,
            "updated": "2000-01-01T00:00:00Z",
            **extra,
        }
    }


def profile(user_id: str, first: str, full: str) -> dict[str, Any]:
    return {"remoteProfile": {"id": user_id, "firstName": first, "fullName": full}}


def departing(when: str) -> dict[str, Any]:
    return {
        "departure": {"airportId": AIRPORT_A, "schedule": {"gateOriginal": when}},
        "arrival": {"scheduledAirportId": AIRPORT_B, "schedule": {"gateOriginal": when}},
    }


def friends_sync() -> bytes:
    me_flight = flight_record()
    # Alex is on the same flight as you: identity is (userId, flightId).
    alex_upcoming = flight_record(ALEX, FLIGHT)
    alex_past = flight_record(ALEX, PAST, archived=True)
    alex_past["flight"].update(departing("2001-05-01T10:00:00Z"))
    sam_hidden = flight_record(SAM, HIDDEN)
    alexis_tracked = flight_record(ALEXIS, TRACKED, isMine=False)
    stranger = flight_record(OTHER, STRANGER_FLIGHT)
    manual = {
        "id": MANUAL,
        "userId": ALEX,
        "flightNumber": "77",
        **departing("2099-03-04T09:00:00Z"),
        "updated": "2000-01-01T00:00:00Z",
    }
    extra = [
        profile(OWNER, "You", "You Example"),
        profile(ALEX, "Alex", "Alex Example"),
        profile(SAM, "Sam", "Sam Example"),
        profile(ALEXIS, "Alexis", "Alexis Test"),
        relation(ALEX, OWNER, delegates=True),
        relation(OWNER, ALEX),
        relation(SAM, OWNER, hiding=True),
        relation(OWNER, SAM, hiding=True),
        # Jamie has no profile record; names come from the relationship itself.
        relation(JAMIE, OWNER, senderFirstName="Jamie", senderProfile={"id": JAMIE}),
        relation(OWNER, JAMIE, delegates=True),
        relation(ALEXIS, OWNER),
        {
            "remoteConnectedFriendPushSetting": {
                "id": "push-alex",
                "userId": OWNER,
                "followedUserId": ALEX,
                "tier": "BASICS",
                "newFlightAlert": True,
            }
        },
        {
            "remoteSingleFriendFlightPushSetting": {
                "id": "push-flight",
                "userId": OWNER,
                "flightId": FLIGHT,
                "tier": "EVERYTHING",
            }
        },
        {"remoteUserManualFlight": manual},
    ]
    records = [me_flight, alex_upcoming, alex_past, sam_hidden, alexis_tracked, stranger]
    return sync_body(records, extra=extra)


@pytest.fixture
def service(client: FlightyClient) -> FlightyService:
    mock_sync(friends_sync())
    return FlightyService(client)


async def test_list_friends_mirrors_connected_friends(service: FlightyService) -> None:
    result = await service.list_friends(TOKEN)
    friends = {item["first_name"]: item for item in result["friends"]}
    assert result["count"] == 4
    assert [item["first_name"] for item in result["friends"]] == ["Alex", "Alexis", "Jamie", "Sam"]
    alex = friends["Alex"]
    assert alex == {
        "user_id": ALEX,
        "first_name": "Alex",
        "full_name": "Alex Example",
        "sharing_with_you": True,
        "you_share_with_them": True,
        "granted_you_manage_access": True,
        "you_granted_manage_access": False,
        "alerts": {"tier": "BASICS", "new_flight_alert": True, "uses_general_preference": False},
        "flights": {"upcoming": 2, "total": 3},
    }
    assert friends["Sam"]["sharing_with_you"] is False
    assert friends["Sam"]["you_share_with_them"] is False
    assert friends["Sam"]["flights"] == {"upcoming": 0, "total": 0}
    assert friends["Jamie"]["full_name"] is None
    assert friends["Jamie"]["you_granted_manage_access"] is True
    assert friends["Jamie"]["you_share_with_them"] is True
    assert friends["Jamie"]["alerts"] is None


async def test_friend_output_never_exposes_identifiers_or_credentials(
    service: FlightyService,
) -> None:
    text = json.dumps(
        [
            await service.list_friends(TOKEN),
            await service.list_friend_flights(TOKEN, when="all"),
        ]
    )
    for value in (APPLE_ID, CLOUD_ID, "synthetic-delegated-secret", "delegatedAuthToken"):
        assert value not in text


async def test_friend_flights_default_to_upcoming_across_friends(service: FlightyService) -> None:
    result = await service.list_friend_flights(TOKEN)
    flights = {(item["friend"]["first_name"], item["id"]) for item in result["flights"]}
    assert flights == {("Alex", FLIGHT), ("Alex", MANUAL), ("Alexis", TRACKED)}
    first = result["flights"][0]
    assert first["id"] == FLIGHT
    assert first["owner_user_id"] == ALEX
    assert first["friend"] == {"user_id": ALEX, "first_name": "Alex", "full_name": "Alex Example"}
    assert first["friend_is_traveling"] is True
    assert first["alert_tier"] == "EVERYTHING"
    assert "is_mine" not in first
    tracked = next(item for item in result["flights"] if item["id"] == TRACKED)
    assert tracked["friend_is_traveling"] is False
    assert tracked["alert_tier"] is None
    manual = next(item for item in result["flights"] if item["id"] == MANUAL)
    assert manual["manual"] is True
    assert "friend" not in result


async def test_hidden_and_unconnected_flights_are_excluded(service: FlightyService) -> None:
    ids = {item["id"] for item in (await service.list_friend_flights(TOKEN, when="all"))["flights"]}
    assert HIDDEN not in ids
    assert STRANGER_FLIGHT not in ids
    assert PAST in ids


@pytest.mark.parametrize("query", ["Alex", "alex example", ALEX, "  ALEX  ", "x exam"])
async def test_friend_filter_by_name_or_id(service: FlightyService, query: str) -> None:
    result = await service.list_friend_flights(TOKEN, friend=query, when="all")
    assert {item["friend"]["user_id"] for item in result["flights"]} == {ALEX}
    assert result["total"] == 3
    assert result["friend"]["user_id"] == ALEX


async def test_friend_filter_errors_name_the_choices(service: FlightyService) -> None:
    with pytest.raises(FlightyError, match="several Flighty Friends: Alex Example .*Alexis Test"):
        await service.list_friend_flights(TOKEN, friend="ale")
    with pytest.raises(FlightyError, match="No Flighty Friend matches 'Taylor'. Friends: .*Jamie"):
        await service.list_friend_flights(TOKEN, friend="Taylor")
    with pytest.raises(FlightyError, match="name or user_id"):
        await service.list_friend_flights(TOKEN, friend=" ")


async def test_friend_who_is_not_sharing(service: FlightyService) -> None:
    result = await service.list_friend_flights(TOKEN, friend="Sam", when="all")
    assert result["total"] == 0
    assert result["note"] == "This friend is not sharing their flights with you."


async def test_friend_flight_filters(service: FlightyService) -> None:
    past = await service.list_friend_flights(TOKEN, friend="Alex", when="past")
    assert [item["id"] for item in past["flights"]] == [PAST]
    archived = await service.list_friend_flights(TOKEN, when="all", archived=True)
    assert [item["id"] for item in archived["flights"]] == [PAST]
    dated = await service.list_friend_flights(
        TOKEN, when="all", start_date="2099-03-01", end_date="2099-03-31"
    )
    assert [item["id"] for item in dated["flights"]] == [MANUAL]
    paged = await service.list_friend_flights(TOKEN, when="all", limit=1, offset=1)
    assert paged["count"] == 1 and paged["next_offset"] == 2
    with pytest.raises(FlightyError, match="YYYY-MM-DD"):
        await service.list_friend_flights(TOKEN, start_date="03/01/2099")


async def test_list_flights_still_lists_only_this_account(service: FlightyService) -> None:
    result = await service.list_flights(TOKEN)
    assert [(item["id"], item["owner_user_id"]) for item in result["flights"]] == [(FLIGHT, OWNER)]


async def test_account_without_friends() -> None:
    mock_sync()
    service = FlightyService(FlightyClient())
    assert (await service.list_friends(TOKEN))["friends"] == []
    assert (await service.list_friend_flights(TOKEN))["flights"] == []
    with pytest.raises(FlightyError, match="no Flighty Friends"):
        await service.list_friend_flights(TOKEN, friend="Alex")


async def test_tools_are_read_only_and_send_no_changes(client: FlightyClient) -> None:
    route = mock_sync(friends_sync())
    server = create_server(client)
    tools = {tool.name: tool for tool in await server.list_tools()}
    for name in ("list_friends", "list_friend_flights"):
        assert tools[name].annotations.read_only_hint is True
        assert "Flighty Friends" in (tools[name].description or "")
    assert "list_friend_flights" in (tools["list_flights"].description or "")
    friends = await server.call_tool("list_friends", {})
    assert friends.structured_content["count"] == 4
    flights = await server.call_tool("list_friend_flights", {"friend": "Alexis"})
    assert [item["id"] for item in flights.structured_content["flights"]] == [TRACKED]
    with pytest.raises(ToolError, match="No Flighty Friend"):
        await server.call_tool("list_friend_flights", {"friend": "Nobody"})
    assert route.call_count == 1  # served from one bodyless account sync
    assert route.calls[0].request.content == b""
