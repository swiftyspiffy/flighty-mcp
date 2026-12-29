"""Closed endpoint catalog. Callers cannot supply arbitrary URLs or HTTP methods."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .config import ACCOUNT, ACCOUNT_DELETION, APP_CONTRACT, DESTRUCTIVE, SOCIAL, TELEMETRY, WRITES

READ: tuple[str, ...] = ()
WRITE = (WRITES,)
DELETE = (WRITES, DESTRUCTIVE)
SOCIAL_WRITE = (WRITES, SOCIAL)
ACCOUNT_WRITE = (WRITES, ACCOUNT)
DESTRUCTIVE_ACCOUNT_WRITE = (WRITES, ACCOUNT, DESTRUCTIVE)
REPORT = (WRITES, TELEMETRY)


@dataclass(frozen=True)
class Endpoint:
    method: str
    path: str
    required_flags: tuple[str, ...]
    request: str | None = None
    response: str | None = None
    json_body: bool = False
    binary_response: bool = False
    destructive: bool = False
    notes: str = "Mutation behavior has not been live-tested."

    @property
    def read_only(self) -> bool:
        return not self.required_flags

    @property
    def telemetry(self) -> bool:
        return TELEMETRY in self.required_flags


# Explicitly classify each sync action. New wire definitions do not grant write access.
# A plan DELETE is checked separately after resolving the nested operation enum.
SYNC_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "addEmailContactAction": ACCOUNT_WRITE,
    "airlineSearchFeedbackAction": WRITE,
    "airportSearchFeedbackAction": WRITE,
    "connectedFriendPushSettingChangeAction": WRITE,
    "connectedFriendRelationshipChangeAction": SOCIAL_WRITE,
    "connectedFriendRelationshipHideChangeAction": SOCIAL_WRITE,
    "deviceChangeAction": ACCOUNT_WRITE,
    "emailForwardingAddAction": ACCOUNT_WRITE,
    "emailForwardingRemoveAction": DESTRUCTIVE_ACCOUNT_WRITE,
    "flightDeleteAction": DELETE,
    "flightArchiveAction": WRITE,
    "flightUnarchiveAction": WRITE,
    "flightSetMineAction": WRITE,
    "flightUnsetMineAction": WRITE,
    "flightFeedbackReportAction": WRITE,
    "flightSearchFeedbackChangeAction": WRITE,
    "howDidYouHearAboutUsSurveyAnswerAction": WRITE,
    "metricKitRawReportAction": REPORT,
    "profileUpdateDetailsAction": ACCOUNT_WRITE,
    "profileUploadAvatarAction": ACCOUNT_WRITE,
    "editPushSettingChangeAction": ACCOUNT_WRITE,
    "singleFriendsFlightPushSettingChangeAction": WRITE,
    "ticketInfoAction": WRITE,
    "deleteTripitAccountAction": DESTRUCTIVE_ACCOUNT_WRITE,
    "liveActivitySettingsChangeAction": ACCOUNT_WRITE,
    "liveActivityPerFlightChangeAction": WRITE,
    "userTimeBasedPromotionChangeAction": ACCOUNT_WRITE,
    "flightDeleteBulkChangeAction": DELETE,
    "userLocationUploadChangeAction": ACCOUNT_WRITE,
    "userFlightNoteUploadChangeAction": WRITE,
    "aircraftTypeSearchFeedbackAction": WRITE,
    "manualFlightChangeAction": WRITE,
    "deleteManualFlightAction": DELETE,
    "resendVerificationEmail": ACCOUNT_WRITE,
    "metricKitCompressedReportAction": REPORT,
    "reportCalendarEventAction": ACCOUNT_WRITE,
    "createFavoriteAirportAction": WRITE,
    "updateFavoriteAirportAction": WRITE,
    "deleteFavoriteAirportAction": DELETE,
    "connectedFriendRelationshipRevokeChangeAction": (WRITES, SOCIAL, DESTRUCTIVE),
    "connectedFriendRelationshipPermissionTierChangeAction": SOCIAL_WRITE,
    "userDetailsUpdateAction": ACCOUNT_WRITE,
    "connectionStepsFeedbackAction": WRITE,
    "profileRemoveAvatarAction": DESTRUCTIVE_ACCOUNT_WRITE,
    "whenToLeavePlanChangeAction": WRITE,
    "passportSharedAction": ACCOUNT_WRITE,
    "inFlightConnectivityReportAction": REPORT,
    "connectedFriendPushSettingResetAction": WRITE,
    "connectedFriendLiveActivitySettingResetAction": WRITE,
    "connectedFriendLiveActivitySettingChangeAction": WRITE,
}
TELEMETRY_ACTIONS = frozenset(
    action for action, flags in SYNC_PERMISSIONS.items() if TELEMETRY in flags
)


ENDPOINTS = {
    "search_flights": Endpoint(
        "POST", "/v1/search", READ, "SearchRequestProto", "SearchResponseProto"
    ),
    "get_flight": Endpoint(
        "GET", "/v1/flight/{flight_id}", READ, response="GetSharingLinkResponseProto"
    ),
    "subscribe_flight": Endpoint(
        "POST", "/v1/flight/{flight_id}/subscribe", WRITE, response="SubscribeFlightResponseProto"
    ),
    "subscribe_random_flight": Endpoint(
        "POST", "/v1/flight/random/subscribe", WRITE, response="SubscribeFlightResponseProto"
    ),
    "sync_account": Endpoint(
        "POST",
        "/v1/sync/full",
        READ,
        response="SyncResponseProto",
        notes="Body is absent. Copies only query items from server nextUrl. Read-only download path.",
    ),
    "apply_changes": Endpoint(
        "POST", "/v1/sync/full", WRITE, "SyncRequestProto", "SyncResponseProto", destructive=True
    ),
    "poll_flight": Endpoint(
        "POST", "/v1/sync/content/flight/{flight_id}", READ, response="SyncResponseProto"
    ),
    "subscribe_shared_flights": Endpoint(
        "POST",
        "/v1/flight/sharing/{share_id}/subscribe",
        SOCIAL_WRITE,
        response="SharingSubscribeFlightResponseProto",
    ),
    "register_anonymous_user": Endpoint(
        "POST", "/v1/user", ACCOUNT_WRITE, "CreateUserRequestProto", "RemoteUser"
    ),
    "delete_account": Endpoint("DELETE", "/v1/user", (WRITES, ACCOUNT_DELETION), destructive=True),
    "register_device": Endpoint(
        "POST", "/v1/device", ACCOUNT_WRITE, "CreateDeviceRequestProto", "RemoteDeviceProto"
    ),
    "link_account": Endpoint(
        "POST",
        "/v1/user/link",
        DESTRUCTIVE_ACCOUNT_WRITE,
        "UserLinkRequestProto",
        destructive=True,
        notes="Approving account authenticates; body token is the incoming approval token. Initiator token issuance/merge semantics remain unverified.",
    ),
    "get_avatar": Endpoint("GET", "/v1/user/{user_id}/avatar", READ, binary_response=True),
    "upload_receipt": Endpoint("POST", "/v1/receipt", ACCOUNT_WRITE, "ReceiptRequestProto"),
    "submit_attribution": Endpoint(
        "POST",
        "/v1/user/attribute",
        REPORT,
        json_body=True,
        notes="Apple Search Ads attribution telemetry. Mutation behavior has not been live-tested.",
    ),
    "mark_year_in_review_viewed": Endpoint(
        "POST", "/v1/user/settings/viewedYearInReview", ACCOUNT_WRITE, json_body=True
    ),
    "request_export": Endpoint(
        "POST", "/v1/user/export", ACCOUNT_WRITE, "TriggerExportRequestProto"
    ),
    "request_bulk_import": Endpoint(
        "POST",
        "/v1/user/triggerBulkImport",
        DESTRUCTIVE_ACCOUNT_WRITE,
        "TriggerBulkImportRequestProto",
        destructive=True,
    ),
    "redeem_promo_code": Endpoint(
        "POST",
        "/v1/user/promocode/{code}/redeem",
        ACCOUNT_WRITE,
        response="RedeemPromoCodeResponseProto",
    ),
    "import_calendar": Endpoint(
        "POST",
        "/v1/sync/calendar",
        DESTRUCTIVE_ACCOUNT_WRITE,
        "CalendarImportRequestProto",
        destructive=True,
    ),
    "lookup_aircraft": Endpoint(
        "POST",
        "/v1/autocomplete/aircraftTypeFromTail",
        READ,
        "AutocompleteAircraftTypeRequestProto",
        "AutocompleteAircraftTypeResponseProto",
    ),
    "get_static_assets": Endpoint(
        "GET",
        "/v1/static_assets",
        READ,
        response="GetStaticAssetsResponse",
        notes="Lists asset metadata, including FLIGHT_LIST_AD_GROUP when supplied. "
        "Use get_schema('CMSFlightListAdGroupProto') for its format. No assets are downloaded.",
    ),
    "get_when_to_leave_holidays": Endpoint(
        "GET",
        "/v1/when-to-leave/online/{flight_id}/holidays",
        READ,
        response="RemotePublicHolidays",
        notes="Flighty 4.12 departure holiday lookup; availability is not live-validated.",
    ),
    "estimate_when_to_leave": Endpoint(
        "POST",
        "/v1/when-to-leave/online/{flight_id}/estimate",
        READ,
        "RemoteWhenToLeavePlan.Inputs",
        "RemoteWhenToLeavePlan.Estimate",
        notes="Preview only; does not save a plan or enable reminders. Availability is not live-validated.",
    ),
    "get_radar_layers": Endpoint(
        "GET", "/v1/radar/layers", READ, response="GetRadarLayersResponseProto"
    ),
    "get_airport_status": Endpoint(
        "GET", "/v1/airport-status/{airport_id}", READ, response="RemoteAirportCardResponseProto"
    ),
    "get_airport_mini_status": Endpoint(
        "GET", "/v1/airport-status/{airport_id}/mini", READ, response="RemoteMiniAirportStatus"
    ),
    "get_airports_home": Endpoint(
        "POST",
        "/v1/airport-status",
        READ,
        "AirportsHomeRequestProto",
        "RemoteAirportsHomeResponseProto",
    ),
    "get_airports_map": Endpoint(
        "POST",
        "/v1/airport-status/map",
        READ,
        "AirportsHomeMapRequestProto",
        "RemoteAirportsHomeMapResponseProto",
    ),
    "get_airport_board": Endpoint(
        "GET",
        "/v1/airport-board/{airport_id}/{direction}",
        READ,
        response="RemoteAirportBoardResponseProto",
    ),
    "create_share_link": Endpoint("POST", "/v1/share", SOCIAL_WRITE, json_body=True),
    "create_friend_invite": Endpoint(
        "POST",
        "/v1/connected-friends/invite-links",
        SOCIAL_WRITE,
        "ConnectedFriendsInviteLinkAcceptRequestProto",
        "ConnectedFriendsInviteLinkResponseProto",
    ),
    "get_friend_invite": Endpoint(
        "GET",
        "/v1/connected-friends/invite-links/{invite_id}",
        READ,
        response="ConnectedFriendsInviteLinkLookupResponseProto",
    ),
    "accept_friend_invite": Endpoint(
        "POST",
        "/v1/connected-friends/invite-links/{invite_id}/accept",
        SOCIAL_WRITE,
        "ConnectedFriendsInviteLinkAcceptRequestProto",
        "ConnectedFriendsInviteLinkAcceptResponseProto",
    ),
    "start_live_activity": Endpoint(
        "POST", "/v1/flight/{flight_id}/liveActivity", WRITE, "StartLiveActivityRequest"
    ),
}


def catalog() -> dict[str, Any]:
    return {
        "app_contract": APP_CONTRACT,
        "operations": {
            name: {
                **asdict(endpoint),
                "read_only": endpoint.read_only,
                "telemetry": endpoint.telemetry,
            }
            for name, endpoint in ENDPOINTS.items()
        },
        "sync_permissions": SYNC_PERMISSIONS,
        "plan_delete_flags": DELETE,
        "telemetry": {
            "setting": TELEMETRY,
            "sync_actions": sorted(TELEMETRY_ACTIONS),
            "operations": sorted(name for name, e in ENDPOINTS.items() if e.telemetry),
            "notes": "Never sent automatically. When the setting is false, these are refused before any request.",
        },
        "browser_only": {
            "tripit": {
                "method": "GET",
                "path": "/v1/external/tripit",
                "query": {"token": "account bearer", "onComplete": "flighty://tripIt"},
                "notes": "Use the app to launch this browser authorization flow. Never put bearer-bearing URLs into chat/logs.",
            },
        },
        "websocket": {
            "url": "wss://websockets.flightyapp.com/ws",
            "client_message": "FlightyWebsocketsClientMessage",
            "server_message": "FlightyWebsocketsServerMessage",
        },
    }
