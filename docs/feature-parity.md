# Feature parity

How Flighty 4.12.8 (build 4932) maps to this server's tools.

Every tool is either an API operation or a view the app shows. The API reference
([endpoints](endpoints.md), [sync actions](sync-actions.md)) covers the
confirmed HTTP and sync contracts. The app also builds views such as friends'
flights from data it already synced. Review those views alongside the protocol
when a new app version ships.

✅ supported · ⚙️ supported through advanced tools (`apply_changes`, `get_account_records`)
· ❌ not supported

## Flights

| App feature | | Tools |
| --- | --- | --- |
| Flight list: My Flights and flights you track for others | ✅ | `list_flights` |
| Friends' flights in the flight list and on the map, with a friend filter | ✅ | `list_friend_flights` |
| Flight details, status, timeline and inbound aircraft | ✅ | `get_flight`, `poll_flight`, `lookup_aircraft` |
| Flight arrival forecasts | ✅ | `list_flights`, `list_friend_flights`, `search_flights`, `get_flight` and other replies containing a flight, when supplied |
| Aircraft Wi-Fi status, predictions and explanations for missing estimates | ✅ | Opt in per request with `include_connectivity=true` on `get_flight` or `search_flights`. Flight lists, subscriptions, `poll_flight` and `get_account_records('remoteFlightConnectivity')` also decode supplied records. |
| Historical forecast flight pages and connectivity detail lookup | ❌ | Response schemas are available via `get_schema`. No separate request contract was verified. |
| Track, archive, mark as My Flight, remove | ✅ | `subscribe_flight`, `set_flight_archived`, `set_flight_mine`, `delete_flight` |
| Manual flights | ✅ | `upsert_manual_flight` |
| Notes | ✅ | `set_flight_note`; read with `get_account_records` |
| Booking details, seats and tickets | ✅ | `update_ticket`; read with `get_account_records` |
| When to Leave | ✅ | `list_when_to_leave_plans`, `save_when_to_leave_plan`, `change_when_to_leave_plan`, `estimate_when_to_leave`, `get_when_to_leave_holidays` |
| Connections (layovers) | ⚙️ | `get_account_records('remoteConnection')` |
| Live Activities | ✅ | `start_live_activity` |

## Search, airports and maps

| App feature | | Tools |
| --- | --- | --- |
| Flight search by number or route; random flight | ✅ | `search_flights`, `subscribe_random_flight` |
| Airport, airline, aircraft and metro-area lookup | ✅ | `search_airports`, `search_airlines`, `search_aircraft_types`, `search_metro_areas` |
| Search feedback | ⚙️ | `apply_changes` |
| Airport boards, status, Airports home and airport maps | ✅ | `get_airport_board`, `get_airport_status`, `get_airport_mini_status`, `get_airports_home`, `get_airports_map` |
| Weather radar | ✅ | `get_radar_layers` |

## Friends and sharing

| App feature | | Tools |
| --- | --- | --- |
| Flighty Friends list and friend details: sharing status, manage access, alerts | ✅ | `list_friends` |
| Your per-friend Live Activity preference and push resets | ✅ | `list_friends`, `change_friend_setting` and the corresponding `apply_changes` actions |
| Invite a friend, look up and accept invitations | ✅ | `create_friend_invite`, `get_friend_invite`, `accept_friend_invite` |
| Hide your flights, remove a friend, permission level, friend and per-flight alerts | ⚙️ | `apply_changes` (`connectedFriend…` and `singleFriendsFlightPushSetting…` actions) |
| Share a flight link; add a shared flight list to Friends' Flights | ✅ | `create_share_link`, `subscribe_shared_flights` |
| Friends you manage: switch into a friend's account after they grant manage access | ❌ | Would mean acting with another account's delegated credential |
| Friends' Passports | ❌ | Computed by the app from each friend's flight history |

## Profile and stats

| App feature | | Tools |
| --- | --- | --- |
| Profile name and photo | ✅ | `apply_changes` profile actions, `remove_profile_avatar`, `get_avatar` |
| Past flights | ✅ | `list_flights(when="past")` |
| Passport, Year in Review, delay and aircraft reports | ❌ | Computed by the app from flight history; `record_passport_shared` and `mark_year_in_review_viewed` only record events, and `get_static_assets` serves the distribution data |

## Account and settings

| App feature | | Tools |
| --- | --- | --- |
| Data export, bulk import, calendar import | ✅ | `request_export`, `request_bulk_import`, `import_calendar` |
| Email import addresses, units, notification and other preferences | ⚙️ | `get_account_records`, `apply_changes` |
| Link an account; TripIt | ✅ | `link_account`; TripIt is a browser flow ([details](api.md#account-linking-and-tripit)) |
| Delete account | ✅ | `delete_account`, off unless separately enabled |
| Subscription, promo codes and receipts | ✅ | `redeem_promo_code`, `upload_receipt` |
| In-flight connectivity and MetricKit reports | ⚙️ | `apply_changes` accepts caller-supplied reports including DNS, reachability and edge timings. See [Telemetry](usage.md#telemetry). |

## Device-only

Flighty 4.12.8 adds dark artwork for eight Passport maps. The sharing screen
can show or hide customization controls. Map styling, image export and the
choice of destination stay in the app. Reading flight history never records
a share. The separate `record_passport_shared` tool requires account writes.

In 4.12.7, `get_static_assets` identifies the flight-list promotion asset
and `get_schema` describes its format. The app handles banner selection,
past-flight upgrade offers and Passport sharing and replay locally.

The 4.12.5 client changes local When to Leave calculations, Passport banner
rendering and device network diagnostics. The MCP reads server estimates and
synced plans. It does not reproduce the app's local preview calculations,
render the Passport banner or run the device probes.

Widgets, Apple Watch, Siri Shortcuts, Spotlight, the app's calendar export,
onboarding and upgrade screens run on the device and have no server
counterpart.
