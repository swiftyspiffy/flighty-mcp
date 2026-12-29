"""Optional MCP tool selection. Write permissions apply independently."""

# Include the lookups needed to find IDs when a group is selected on its own.
FLIGHT_LOOKUPS = (
    "list_flights",
    "search_flights",
    "search_airports",
    "search_airlines",
    "search_metro_areas",
)

TOOL_GROUPS: dict[str, tuple[str, ...]] = {
    "flights": (*FLIGHT_LOOKUPS, "get_flight", "poll_flight"),
    "management": (
        *FLIGHT_LOOKUPS,
        "search_aircraft_types",
        "lookup_aircraft",
        "subscribe_flight",
        "subscribe_random_flight",
        "delete_flight",
        "set_flight_archived",
        "set_flight_mine",
        "update_ticket",
        "set_flight_note",
        "upsert_manual_flight",
        "start_live_activity",
    ),
    "airports": (
        "search_airports",
        "get_airport_status",
        "get_airport_mini_status",
        "get_airports_home",
        "get_airports_map",
        "get_airport_board",
        "get_radar_layers",
    ),
    "friends": (
        "list_friends",
        "list_friend_flights",
        "change_friend_setting",
        "create_friend_invite",
        "get_friend_invite",
        "accept_friend_invite",
        "create_share_link",
        "subscribe_shared_flights",
    ),
    "planning": (
        "list_flights",
        "list_when_to_leave_plans",
        "save_when_to_leave_plan",
        "change_when_to_leave_plan",
        "get_when_to_leave_holidays",
        "estimate_when_to_leave",
    ),
    "account": (
        "sync_account",
        "get_account_records",
        "get_avatar",
        "remove_profile_avatar",
        "record_passport_shared",
        "register_anonymous_user",
        "delete_account",
        "register_device",
        "link_account",
        "upload_receipt",
        "mark_year_in_review_viewed",
        "request_export",
        "request_bulk_import",
        "redeem_promo_code",
        "import_calendar",
    ),
    "advanced": (
        "sync_account",
        "get_account_records",
        "wait_for_sync",
        "get_static_assets",
        "apply_changes",
        "submit_attribution",
    ),
}


def excluded_tools(selected: tuple[str, ...]) -> dict[str, str]:
    """Suggest one group for each missing tool, preferring the first group listed."""
    if selected == ("all",):
        return {}
    available = {name for group in selected for name in TOOL_GROUPS[group]}
    missing: dict[str, str] = {}
    for group, tools in TOOL_GROUPS.items():
        for name in tools:
            if name not in available:
                missing.setdefault(name, group)
    return missing
