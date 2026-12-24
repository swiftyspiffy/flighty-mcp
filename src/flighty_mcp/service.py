"""Account views and common flight edits over the API client."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import proto
from .client import FlightyClient, Snapshot, timestamp, uuid_text
from .config import MIN_SYNC_INTERVAL
from .errors import FlightyError


def local_time(value: str | None, timezone: str | None) -> str | None:
    if not value:
        return None
    try:
        zone = ZoneInfo(timezone or "UTC")
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("UTC")
    return timestamp(value).astimezone(zone).isoformat()


def flight_summary(
    record: dict[str, Any], snapshot: Snapshot, *, manual: bool = False
) -> dict[str, Any]:
    flight = record if manual else record.get("flight", {})
    airports = {item["id"]: item for item in snapshot.items("remoteAirport")}
    airlines = {item["id"]: item for item in snapshot.items("remoteAirline")}
    departure, arrival = flight.get("departure", {}), flight.get("arrival", {})
    origin = airports.get(departure.get("airportId"), departure.get("airport", {}))
    destination = airports.get(
        arrival.get("actualAirportId") or arrival.get("scheduledAirportId"),
        arrival.get("actualAirport") or arrival.get("scheduledAirport", {}),
    )
    airline = airlines.get(flight.get("airlineId"), flight.get("airline", {}))
    depart_schedule, arrive_schedule = departure.get("schedule", {}), arrival.get("schedule", {})
    number = flight.get("flightNumber", "")
    scheduled = depart_schedule.get("gateOriginal")
    return {
        "id": record["id"],
        "manual": manual,
        "owner_user_id": record.get("userId"),
        "flight_number": (
            (airline.get("iata") or airline.get("icao") or "") + " " + number
        ).strip(),
        "airline": airline.get("name"),
        "airline_id": flight.get("airlineId"),
        "origin": {
            "id": departure.get("airportId"),
            "iata": origin.get("iata"),
            "name": origin.get("name"),
            "timezone": origin.get("timezone"),
        },
        "destination": {
            "id": arrival.get("actualAirportId") or arrival.get("scheduledAirportId"),
            "iata": destination.get("iata"),
            "name": destination.get("name"),
            "timezone": destination.get("timezone"),
        },
        "departure_scheduled": scheduled,
        "departure_local": local_time(scheduled, origin.get("timezone")),
        "departure_estimated": depart_schedule.get("gateEstimated"),
        "departure_actual": depart_schedule.get("gateActual"),
        "arrival_scheduled": arrive_schedule.get("gateOriginal"),
        "arrival_local": local_time(
            arrive_schedule.get("gateOriginal"), destination.get("timezone")
        ),
        "arrival_estimated": arrive_schedule.get("gateEstimated"),
        "arrival_actual": arrive_schedule.get("gateActual"),
        "departure_gate": departure.get("gate"),
        "arrival_gate": arrival.get("gate"),
        "departure_terminal": departure.get("terminal"),
        "arrival_terminal": arrival.get("terminal"),
        "canceled": flight.get("isCanceled", False),
        "archived": record.get("archived", False),
        "is_mine": record.get("isMine", False),
        "distance_km": flight.get("distance", flight.get("distanceKm")),
        "equipment": flight.get("equipment"),
        "updated": record.get("updated"),
    }


def cache_info(snapshot: Snapshot) -> dict[str, Any]:
    return {
        "fetched_at": snapshot.fetched_at,
        "pages": snapshot.pages,
        "minimum_refresh_interval_seconds": MIN_SYNC_INTERVAL,
        "refresh_limited": snapshot.refresh_limited,
        "schema_unknown_fields_present": snapshot.unknown_fields,
    }


def check_list_arguments(
    when: str, limit: int, offset: int, start_date: str | None, end_date: str | None
) -> None:
    if when not in {"all", "upcoming", "past"} or not 1 <= limit <= 200 or offset < 0:
        raise FlightyError(
            "Invalid list filter/pagination; limit must be 1..200 and offset nonnegative."
        )
    for date in (start_date, end_date):
        if date:
            try:
                datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                raise FlightyError("Dates must use YYYY-MM-DD.") from None
    if start_date and end_date and start_date > end_date:
        raise FlightyError("start_date must not follow end_date.")


def filter_flights(
    records: list[tuple[dict[str, Any], bool]],
    snapshot: Snapshot,
    *,
    when: str = "all",
    mine_only: bool = False,
    archived: bool | None = None,
    origin: str | None = None,
    destination: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    details: bool = False,
) -> list[dict[str, Any]]:
    # Connectivity belongs to the underlying flight, even when several users track it.
    connectivity = {
        item["flightId"]: item
        for item in snapshot.items("remoteFlightConnectivity")
        if item.get("flightId")
    }
    found = []
    now = datetime.now(UTC)
    for record, manual in records:
        summary = flight_summary(record, snapshot, manual=manual)
        dep = summary["departure_scheduled"]
        dep_time = timestamp(dep) if dep else None
        if mine_only and not summary["is_mine"]:
            continue
        if archived is not None and summary["archived"] != archived:
            continue
        if when == "upcoming" and (not dep_time or dep_time < now):
            continue
        if when == "past" and (not dep_time or dep_time >= now):
            continue
        if origin and origin.casefold() not in str(summary["origin"]).casefold():
            continue
        if destination and destination.casefold() not in str(summary["destination"]).casefold():
            continue
        local_date = (summary["departure_local"] or "")[:10]
        if start_date and local_date < start_date:
            continue
        if end_date and (not local_date or local_date > end_date):
            continue
        if not manual:
            flight = record.get("flight", {})
            if "arrivalForecast" in flight:
                forecast = flight["arrivalForecast"]
                summary["arrival_forecast"] = forecast
                if expiry := forecast.get("expiresAt"):
                    summary["arrival_forecast_expired"] = timestamp(expiry) <= now
            flight_id = flight.get("id") or record["id"]
            if flight_id in connectivity:
                # Restore implicit proto3 defaults only within a supplied state.
                info = copy.deepcopy(connectivity[flight_id])
                if "assignedAircraft" in info:
                    info["assignedAircraft"].setdefault("status", "UNKNOWN")
                elif "predicted" in info:
                    info["predicted"].setdefault("predictedPercent", 0)
                elif "information" in info:
                    info["information"].setdefault("reason", "UNSPECIFIED")
                summary["flight_connectivity"] = info
        if details:
            summary["record"] = record
        found.append(summary)
    found.sort(key=lambda item: (item["departure_scheduled"] or "9999", item["id"]))
    return found


def page_flights(
    found: list[dict[str, Any]], snapshot: Snapshot, *, limit: int, offset: int
) -> dict[str, Any]:
    return {
        "total": len(found),
        "count": len(found[offset : offset + limit]),
        "offset": offset,
        "limit": limit,
        "next_offset": offset + limit if offset + limit < len(found) else None,
        "flights": found[offset : offset + limit],
        "cache": cache_info(snapshot),
    }


def friend_directory(snapshot: Snapshot) -> dict[str, dict[str, Any]]:
    """The account's Flighty Friends, keyed by user ID.

    Each friendship is two one-way relationship records. The friend-to-you record
    says whether they share their flights with you (senderHidingFlights is their
    hide switch) and whether they granted you manage access; the you-to-friend
    record carries your own settings. Only names and IDs are returned, never the
    Apple/iCloud identifiers or delegated credentials those records also hold.
    """
    me = snapshot.account_id
    profiles = {item.get("id"): item for item in snapshot.items("remoteProfile")}
    friends: dict[str, dict[str, Any]] = {}

    def entry(
        user_id: str, profile: dict[str, Any] | None, first_name: str | None
    ) -> dict[str, Any]:
        friend = friends.setdefault(
            user_id,
            {
                "user_id": user_id,
                "first_name": None,
                "full_name": None,
                "sharing_with_you": False,
                "you_share_with_them": False,
                "granted_you_manage_access": False,
                "you_granted_manage_access": False,
                "alerts": None,
            },
        )
        source = profiles.get(user_id) or profile or {}
        friend["first_name"] = friend["first_name"] or source.get("firstName") or first_name
        friend["full_name"] = friend["full_name"] or source.get("fullName")
        return friend

    for relation in snapshot.items("remoteConnectedFriendRelationship"):
        sender, receiver = relation.get("senderUserId"), relation.get("receiverUserId")
        shared = not relation.get("senderHidingFlights", False)
        delegated = bool(relation.get("delegatesAccess", False))
        if receiver == me and sender and sender != me:
            friend = entry(sender, relation.get("senderProfile"), relation.get("senderFirstName"))
            friend["sharing_with_you"] = friend["sharing_with_you"] or shared
            friend["granted_you_manage_access"] = friend["granted_you_manage_access"] or delegated
        elif sender == me and receiver and receiver != me:
            friend = entry(
                receiver, relation.get("receiverProfile"), relation.get("receiverFirstName")
            )
            friend["you_share_with_them"] = friend["you_share_with_them"] or shared
            friend["you_granted_manage_access"] = friend["you_granted_manage_access"] or delegated
    for setting in snapshot.owned("remoteConnectedFriendPushSetting"):
        followed = friends.get(setting.get("followedUserId", ""))
        if followed is not None:
            followed["alerts"] = {
                "tier": setting.get("tier", "NONE"),
                "new_flight_alert": bool(setting.get("newFlightAlert", False)),
                "uses_general_preference": bool(setting.get("isDefault", False)),
            }
    for setting in snapshot.owned("remoteConnectedFriendLiveActivitySetting"):
        followed = friends.get(setting.get("followedUserId", ""))
        if followed is not None:
            followed["live_activity"] = {
                "enabled": bool(setting.get("enabled", False)),
                "uses_general_preference": bool(setting.get("isDefault", False)),
            }
    return friends


def friend_sort_key(friend: dict[str, Any]) -> tuple[str, str]:
    return ((friend["full_name"] or friend["first_name"] or "").casefold(), friend["user_id"])


def friend_flight_records(
    snapshot: Snapshot, friend: dict[str, Any]
) -> list[tuple[dict[str, Any], bool]]:
    """Regular and manual flights a friend currently shares with this account."""
    if not friend["sharing_with_you"]:
        return []
    user_id = friend["user_id"]
    records = [
        (record, False)
        for record in snapshot.items("remoteUserFlight")
        if record.get("userId") == user_id
    ]
    records.extend(
        (record, True)
        for record in snapshot.items("remoteUserManualFlight")
        if record.get("userId") == user_id
    )
    return records


def find_friend(directory: dict[str, dict[str, Any]], query: str) -> dict[str, Any]:
    """Match a friend by user ID, first name or full name; then by part of a name."""
    wanted = query.strip().casefold()
    if not wanted:
        raise FlightyError("friend must be a name or user_id; omit it for all friends.")
    friends = sorted(directory.values(), key=friend_sort_key)
    matches = [
        friend
        for friend in friends
        if wanted
        in {
            friend["user_id"].casefold(),
            (friend["first_name"] or "").casefold(),
            (friend["full_name"] or "").casefold(),
        }
    ] or [
        friend
        for friend in friends
        if wanted in " ".join(filter(None, (friend["first_name"], friend["full_name"]))).casefold()
    ]
    if len(matches) == 1:
        return matches[0]
    if not friends:
        raise FlightyError("This account has no Flighty Friends.")

    def names(items: list[dict[str, Any]]) -> str:
        return ", ".join(
            f"{item['full_name'] or item['first_name'] or 'unnamed'} ({item['user_id']})"
            for item in items
        )

    if matches:
        raise FlightyError(
            f"{query!r} matches several Flighty Friends: {names(matches)}. Use a full name or user_id."
        )
    raise FlightyError(f"No Flighty Friend matches {query!r}. Friends: {names(friends)}.")


class FlightyService:
    def __init__(self, client: FlightyClient) -> None:
        self.client = client

    async def list_flights(
        self,
        token: str,
        *,
        when: str = "all",
        mine_only: bool = False,
        archived: bool | None = None,
        origin: str | None = None,
        destination: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 50,
        offset: int = 0,
        refresh: bool = False,
        details: bool = False,
    ) -> dict[str, Any]:
        check_list_arguments(when, limit, offset, start_date, end_date)
        snapshot = await self.client.snapshot(token, refresh=refresh)
        normal = [(record, False) for record in snapshot.owned("remoteUserFlight")]
        normal.extend((record, True) for record in snapshot.owned("remoteUserManualFlight"))
        found = filter_flights(
            normal,
            snapshot,
            when=when,
            mine_only=mine_only,
            archived=archived,
            origin=origin,
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            details=details,
        )
        return page_flights(found, snapshot, limit=limit, offset=offset)

    async def list_friends(self, token: str, *, refresh: bool = False) -> dict[str, Any]:
        snapshot = await self.client.snapshot(token, refresh=refresh)
        now = datetime.now(UTC)
        friends = []
        for friend in sorted(friend_directory(snapshot).values(), key=friend_sort_key):
            records = friend_flight_records(snapshot, friend)
            upcoming = 0
            for record, manual in records:
                flight = record if manual else record.get("flight", {})
                departure = flight.get("departure", {}).get("schedule", {}).get("gateOriginal")
                upcoming += bool(departure and timestamp(departure) >= now)
            friends.append({**friend, "flights": {"upcoming": upcoming, "total": len(records)}})
        return {"count": len(friends), "friends": friends, "cache": cache_info(snapshot)}

    async def list_friend_flights(
        self,
        token: str,
        *,
        friend: str | None = None,
        when: str = "upcoming",
        archived: bool | None = None,
        origin: str | None = None,
        destination: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 50,
        offset: int = 0,
        refresh: bool = False,
        details: bool = False,
    ) -> dict[str, Any]:
        check_list_arguments(when, limit, offset, start_date, end_date)
        snapshot = await self.client.snapshot(token, refresh=refresh)
        directory = friend_directory(snapshot)
        selected = (
            [find_friend(directory, friend)] if friend is not None else list(directory.values())
        )
        records = [entry for item in selected for entry in friend_flight_records(snapshot, item)]
        found = filter_flights(
            records,
            snapshot,
            when=when,
            archived=archived,
            origin=origin,
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            details=details,
        )
        flight_alerts = {
            item.get("flightId"): item.get("tier", "NONE")
            for item in snapshot.owned("remoteSingleFriendFlightPushSetting")
        }
        for summary in found:
            owner = directory[summary["owner_user_id"]]
            # From the friend's side: isMine marks a flight they are on themselves.
            summary["friend_is_traveling"] = summary.pop("is_mine")
            summary["friend"] = {key: owner[key] for key in ("user_id", "first_name", "full_name")}
            summary["alert_tier"] = flight_alerts.get(summary["id"])
        result = page_flights(found, snapshot, limit=limit, offset=offset)
        if friend is not None:
            result["friend"] = selected[0]
            if not selected[0]["sharing_with_you"]:
                result["note"] = "This friend is not sharing their flights with you."
        return result

    async def account_records(
        self, token: str, kind: str, *, limit: int = 50, offset: int = 0, refresh: bool = False
    ) -> dict[str, Any]:
        kinds = [f["json_name"] for f in proto.SCHEMA["SyncResponseData"]["fields"]]
        if kind not in kinds or not 1 <= limit <= 200 or offset < 0:
            raise FlightyError(
                "Invalid record kind/limit/offset. Use get_schema('SyncResponseData') for kinds."
            )
        snapshot = await self.client.snapshot(token, refresh=refresh)
        owned_kinds = {
            "remoteUserFlight",
            "remoteUserManualFlight",
            "remoteWhenToLeavePlan",
            "remoteConnectedFriendLiveActivitySetting",
        }
        records = snapshot.owned(kind) if kind in owned_kinds else snapshot.items(kind)
        return {
            "kind": kind,
            "total": len(records),
            "records": records[offset : offset + limit],
            "next_offset": offset + limit if offset + limit < len(records) else None,
            "cache": cache_info(snapshot),
        }

    async def list_when_to_leave_plans(
        self,
        token: str,
        *,
        flight_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
        refresh: bool = False,
    ) -> dict[str, Any]:
        if not 1 <= limit <= 200 or offset < 0:
            raise FlightyError("limit must be 1..200 and offset nonnegative.")
        if flight_id is not None:
            flight_id = uuid_text(flight_id)
        snapshot = await self.client.snapshot(token, refresh=refresh)
        plans = [
            item
            for item in snapshot.owned("remoteWhenToLeavePlan")
            if flight_id is None or item.get("flight", {}).get("flightId") == flight_id
        ]
        plans.sort(key=lambda item: str(item.get("planId", "")))
        return {
            "total": len(plans),
            "plans": plans[offset : offset + limit],
            "next_offset": offset + limit if offset + limit < len(plans) else None,
            "cache": cache_info(snapshot),
        }

    async def search_catalog(
        self, token: str, kind: str, query: str, limit: int = 20
    ) -> dict[str, Any]:
        if (
            kind not in {"remoteAirport", "remoteAirline", "remoteAircraftType", "remoteMetroArea"}
            or not 1 <= limit <= 100
        ):
            raise FlightyError("Unsupported catalog or limit.")
        snapshot = await self.client.snapshot(token)
        needle = query.strip().casefold()
        matches = [
            item
            for item in snapshot.items(kind)
            if needle
            in " ".join(
                str(item.get(key, ""))
                for key in ("id", "name", "iata", "icao", "city", "country", "modelName")
            ).casefold()
        ]
        matches.sort(
            key=lambda item: (
                str(item.get("iata", "")).casefold() != needle,
                str(item.get("name", "")),
            )
        )
        return {"total": len(matches), "results": matches[:limit], "cache": cache_info(snapshot)}

    async def update_ticket(
        self, token: str, flight_id: str, fields: dict[str, Any]
    ) -> dict[str, Any]:
        self.client.require_writes()
        uuid_text(flight_id)
        allowed = {"pnr", "seatNumber", "seatPosition", "cabinClass", "flightReason"}
        if not fields or set(fields) - allowed or any(value is None for value in fields.values()):
            raise FlightyError(
                "Supply non-null ticket fields: pnr, seatNumber, seatPosition, cabinClass, flightReason."
            )
        snapshot = await self.client.snapshot(token, refresh=True, fresh_for_write=True)
        tickets = [
            item
            for item in snapshot.items("remoteTicket")
            if item.get("flightId") == flight_id
            and item.get("userId", snapshot.account_id) == snapshot.account_id
        ]
        payload = {
            key: value for key, value in (tickets[0] if tickets else {}).items() if key in allowed
        }
        payload.update(copy.deepcopy(fields))
        payload["flightId"] = flight_id
        return await self.client.apply_changes(token, [{"ticketInfoAction": payload}])
