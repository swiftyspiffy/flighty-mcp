# API guide

Supported endpoints, request formats and operational limitations.

- [Every ordinary HTTP endpoint and its tool](endpoints.md)
- [All 50 sync actions and their field tags](sync-actions.md)
- [How the tools map to the app's features](feature-parity.md)
- [Flighty 4.12.8 compatibility](#flighty-4128-compatibility)
- [Flighty 4.12.7 additions](#flighty-4127-additions)
- [Flighty 4.12.5 additions](#flighty-4125-additions)
- [`schema.json`](../src/flighty_mcp/data/schema.json) contains 382 definitions
  (373 API, six statistics-distribution and three CMS definitions).
- [Browse, validate and compare schemas by Flighty iOS version and build](../schemas/flighty/README.md)

## Transport

Origin: `https://api.flightyapp.com`. HTTPS verification is enabled. No arbitrary
API-base override or redirect following. Per-request headers:

```text
Authorization: Bearer <account credential>
Accept: application/x-protobuf
Content-Type: application/x-protobuf
Accept-Encoding: gzip
User-Agent: Flighty 4.12.8 (4932) com.flightyapp.flighty
X-Flighty-Locale: en_US
X-Flighty-Client-Capabilities: <unpadded base64url protobuf>
Device: <existing registered device ID, when configured>
X-Flighty-Sent-At: <Unix time in milliseconds; POST /v1/sync/full only>
```

JSON-specific operations switch Content-Type/Accept to `application/json`.
`X-Flighty-Sent-At` is computed for each account-sync request, both bodyless
downloads (every page) and change batches, matching the app. Callers cannot
supply or override it, and other endpoints do not send it.
By default the capability header encodes `ClientCapabilitiesProto` with generations `AIRPORT=1`
and `WHEN_TO_LEAVE_PLAN=1`, with features `NON_ACTUAL_GATES`,
`FLIGHT_CONTENT_IDS_ON_SYNC`, and `WHEN_TO_LEAVE`. Device registration and device
sync changes default their new `capabilities` field to the same payload when the
caller omits it. Explicit advanced payloads are preserved. Overriding User-Agent
does not change the supported schema or capabilities.
No device identity is generated automatically. HTTP errors report status/operation, not response bodies, credentials or sync cursors.
No automatic retries are performed. Server quotas are undocumented. Search quota responses and HTTP 429 are surfaced
without retries.

The account token is a bearer JWT issued by `flighty-api`. The JWT subject is
used only to select account-owned records *after* an authenticated API read.
Local claim decoding is not signature verification and is not an authorization
boundary. Cache separation uses the entire credential's fingerprint.

## Read-only account sync

`sync_account` / cached listing tools send `POST /v1/sync/full` **without a
body**, matching the app's no-outgoing-changes branch. They do not send an empty
replacement account or a list of desired flights. No `changes` field is sent.

`SyncResponseProto` contains `data[]` and `pagination { nextUrl, moreData }`.
Only query parameters from `nextUrl` are copied onto the fixed sync path, as
the app does. All pages must complete before caching. Read refreshes within 60 seconds reuse
the last complete snapshot. Cycles, missing cursors,
page limits, response limits or schema failures abort without caching partial data.

The stream includes reference catalogs, other accessible users, updates and
pre-existing deletion markers. Flight identity is **(userId, flightId)**, not
flightId alone. `list_flights` and the other listing tools select this account's
records, prefer newer updates and exclude deletion markers by default.
`list_friends` and `list_friend_flights` read connected friends' records instead
(see [Flighty Friends](#flighty-friends)). Receiving a deletion marker never
causes this client to send a deletion. `get_account_records` exposes all supported
categories, redacting credentials. Its flight and When to Leave plan categories
also restrict ownership, as does `remoteConnectedFriendLiveActivitySetting`. Plans merge by `(userId, planId)`; timestamp tombstones
and the `DELETED` lifecycle are excluded from ordinary reads.

## Flighty Friends

The account sync includes the account's connected friends and the flights they
share. There is no separate request: the app builds its friends views (flight
list filter, map, friend detail screen) from the same download.

- `remoteConnectedFriendRelationship` has one record per direction. The record
  with the friend as sender and this account as receiver describes what the friend
  shares: `senderHidingFlights` is their hide switch (what
  `connectedFriendRelationshipHideChangeAction.hidingMyFlights` sets) and
  `delegatesAccess` means they granted this account manage access. The reverse
  record holds this account's settings for them. Records also carry Apple and
  iCloud identifiers, `otherUserProductId` and `delegatedAuthToken`; the friends
  tools return none of these, and token fields are redacted everywhere.
- `remoteProfile` gives friends' `firstName` and `fullName`. Relationship records
  embed `senderProfile`/`receiverProfile` and first names, used as fallbacks.
- `remoteUserFlight` and `remoteUserManualFlight` records with a friend's `userId`
  are their shared flights. A flight you and a friend both track appears once for
  each of you. Live data showed friends sharing flights they are on (`isMine`),
  reported as `friend_is_traveling`.
- `remoteConnectedFriendPushSetting` holds this account's alert tier and new-flight
  alert for a followed friend (`isDefault` when it follows the general preference);
  `remoteSingleFriendFlightPushSetting` holds a per-flight tier.
- `remoteConnectedFriendLiveActivitySetting` links the account's preference to
  `followedUserId`. A missing record leaves `live_activity` absent. A present
  record with an omitted `enabled` scalar means false under proto3. The same
  rule applies to `isDefault`, returned as `uses_general_preference`.
  [Change or reset a preference](usage.md#changing-a-friend-preference) with
  `change_friend_setting` or the corresponding sync action.

`list_friend_flights` includes flights only from friends whose friend-to-you record
is not hiding flights, and ignores flights from users without a relationship
record. The manage-access fields follow the protocol direction described above; no
account with manage access was available to confirm them live. Switching into a
friend's account with manage access (the app's "Friends you manage") is not
supported; see [feature parity](feature-parity.md).

## Payloads and discovery

Call `get_schema` to inspect a complete definition. Pass ProtoJSON objects to
tools; the client serializes binary protobuf. The upstream protobuf endpoints
are **not** assumed to accept JSON.

- Dates for flight search: `YYYY-MM-DD`.
- Timestamps: RFC3339 with timezone, e.g. `2099-01-02T20:00:00Z`.
- Enums: supported names, e.g. `BUSINESS`; numeric values are also ProtoJSON.
- Binary fields: base64 strings.
- Oneof: set exactly one member, never both alternatives.
- `null` follows protobuf JSON parsing, not a documented server patch contract.
- Unknown request fields are rejected. Do not guess a missing field spelling.

`get_endpoint_catalog` lists required flags and current [permissions](usage.md#writes)
without contacting Flighty. Generic endpoint tools accept `payload`, `path` and
(only where documented) `query`. Account linking, calendar import and bulk
import require account and destructive permissions plus
`confirm_destructive=true`. Examples with synthetic values follow.

```json
{
  "tool": "get_airport_status",
  "arguments": {
    "path": {"airport_id": "20000000-0000-4000-8000-000000000001"}
  }
}
```

```json
{
  "tool": "request_export",
  "arguments": {"payload": {"email": "test@example.invalid"}}
}
```

An export request sends email; it is classified as mutating and is not part of
live read tests. `import_calendar` accepts the `source` query variant observed in
the app: `initialSync`, `periodicSync`, `calendarChanges` or `silentPush`.
Use `get_schema('CalendarImportRequestProto')` for the body.

JSON endpoint bodies:

| Tool | Body |
| --- | --- |
| `submit_attribution` | `{ "token": "<ASA attribution token>", "service": "ASA" }` |
| `mark_year_in_review_viewed` | `{ "year": "2099" }`; year is a string |
| `create_share_link` | `{ "items": ["https://live.flighty.app/<share-id>"] }` |

`subscribe_flight` sends a bodyless POST with `is_passenger=true/false`.
`subscribe_shared_flights` can include `source=SHARED_WITH_YOU` and the
`is_passenger` query where applicable. It is mutating even though it has no body.

## Sync edits

Every change has a timestamp and one action:

```json
{
  "changes": [
    {
      "timestamp": "2099-01-01T00:00:00Z",
      "userFlightNoteUploadChangeAction": {
        "flightId": "10000000-0000-4000-8000-000000000001",
        "note": "Synthetic example"
      }
    }
  ]
}
```

`apply_changes` accepts the **array** above, generates omitted timestamps, validates
the entire batch, and only then submits one protobuf request. Maximum 100 actions.
Each [sync action](sync-actions.md) has an explicit permission classification.
A disabled or unclassified action blocks the entire batch. Destructive actions
require `FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true` and `confirm_destructive=true`.
An explicit `ownerUserId` must match the current account. The tool never performs
automatic retries. A failed or interrupted response does not prove no mutation
occurred: inspect current state before retrying a write.

`delete_flight` requires destructive writes and the exact flight UUID as confirmation. `manual=true`
selects the manual-flight action. For own-account deletes, `ownerUserId` is
omitted and the bearer-authenticated account supplies the implicit owner. A
successful acknowledgment still requires readback to verify removal.
`delete_account` is a distinct DELETE route
protected by a separate environment switch and an exact account-ID confirmation.

`update_ticket` reads current ticket data before merging supplied fields. It
preserves the other editable values: `pnr`, `seatNumber`, `seatPosition`,
`cabinClass` and `flightReason`. It cannot preserve server-owned timestamps:
`created`, `updated` and `deleted` exist in `RemoteTicket`, but not in the ticket
edit request. Live testing observed `created` reset during an ordinary seat edit.
Do not attempt to restore it with unknown fields or an older action timestamp.
Concurrent phone edits and undocumented backend behavior can still affect values.
Generic/manual actions should be treated as complete replacements unless
supervised testing establishes otherwise.
Manual gate/runway Original/Actual fields are timestamps; `departureGate` and
`arrivalGate` are the text gate identifiers.

## Flighty 4.12 departure plans and Passport additions

The two new HTTP operations use binary protobuf and do not submit sync changes:

| Tool | Request | Response |
| --- | --- | --- |
| `get_when_to_leave_holidays` | `GET /v1/when-to-leave/online/{flight_id}/holidays`, no body | `RemotePublicHolidays` |
| `estimate_when_to_leave` | `POST /v1/when-to-leave/online/{flight_id}/estimate`, `RemoteWhenToLeavePlan.Inputs` | `RemoteWhenToLeavePlan.Estimate` |

Both generic endpoint tools take `path: {"flight_id": "<flight UUID>"}`. The estimate
also takes `payload` matching the inputs schema. Neither accepts query parameters.
An estimate previews travel/traffic data; saving a plan and enabling reminders
requires the separate sync mutation. Both lookups passed scoped live checks on one
account; access on other accounts/subscription tiers remains unverified. For driving
previews, use typed coordinate places and departure context, and omit nativePreview.
A saved app-state payload is not necessarily a valid server-preview request; see
[validation details](testing.md).

`list_when_to_leave_plans` reads the account's saved plans through the cached,
bodyless sync path, optionally filtered by flight UUID. It returns complete
`inputs` and `derived` state, including leave times, route estimates, traffic,
verification/monitoring, freshness and failure information. Stopped and expired
plans remain visible. `get_account_records('remoteWhenToLeavePlan')` and the
corresponding account resource expose the same owned, nondeleted records.

`save_when_to_leave_plan(plan_id, flight_id, inputs)` submits a `SAVE` action.
Use the existing server plan ID when editing and provide complete inputs; this
tool does not merge omitted fields. For a new plan, supply a fresh UUID. Creation
was verified on one disposable regular flight; broader account/eligibility
behavior remains unverified. Inputs support manual or
automatic driving travel, starting/destination places, total/itemized airport
allowances, buffers, traffic updates and departure reminders. Inspect the schema
before constructing them. Example inputs for manual planning:

```json
{
  "travelMode": "MANUAL",
  "manualDurationSeconds": "1800",
  "allowance": {"mode": "TOTAL", "totalSeconds": "7200"},
  "travelBufferSeconds": "600",
  "departureRemindersRequested": true
}
```

`change_when_to_leave_plan` sends `DISABLE`, `DELETE`, or `REQUEST_REFRESH` for a
known plan ID. `DELETE` requires destructive writes and `confirm_destructive=true`, including when sent
through generic `apply_changes`. Numeric enum value 3 receives the same check.
The compiled diagnostic commands `SIMULATE_TRAFFIC` and `RESET_TRAFFIC_ALERT`
are also represented; their production availability is unverified. Simulation
seconds must be nonnegative and may only accompany `SIMULATE_TRAFFIC`.

The new sync action tags are `profileRemoveAvatarAction=45`,
`whenToLeavePlanChangeAction=46`, and `passportSharedAction=47`.
`remove_profile_avatar` requires account and destructive permissions and confirmation.
`record_passport_shared(year, occurred_at)` records an explicitly requested event;
it does not create or send an image, and is never called automatically.
All writes return the existing compact acknowledgment and require readback.

`GET /v1/static_assets` recognizes `USER_STATS_DISTRIBUTIONS=7`. Its
`downloadUrl` identifies a separate asset; this server returns the listing and
does not download arbitrary asset/CDN URLs or forward credentials to them. The
six `CLIUserStatsDistributionsProto` definitions describe its yearly global,
airline and airport percentile thresholds and can be inspected with `get_schema`.
Python callers can decode already-downloaded protobuf bytes with
`proto.decode('CLIUserStatsDistributionsProto', data)`.
Airport-bearing responses also decode the new `RemoteAirport.isSchengen` field.

The 4.11.1-to-4.12 comparison found no confirmed removed HTTP route. All previous
API definitions and existing tags remain. Three new debug response definitions
are discoverable as schemas, with no invented HTTP routes. The new app's local
past-flight search, friend ordering and Passport rendering are not separate
Flighty API calls and are not reimplemented by this protocol update.

## Flighty 4.12.4 additions

Flighty 4.12.4 (4909) adds two protocol changes:

- Every `POST /v1/sync/full` carries `X-Flighty-Sent-At`, the send time in Unix
  milliseconds (see [Transport](#transport)).
- Sync action tag 48, `inFlightConnectivityReportAction`, with 22 nested message
  and enum definitions. The app uses it to upload in-flight connectivity
  diagnostics: request/ping timings, path and radio state, Wi-Fi SSID/BSSID,
  gateway addresses, Live Activity freshness, battery and app build.

The connectivity report is app telemetry. `get_schema` describes it, and
`apply_changes` submits it only when a call includes it; there is no dedicated tool.
This and other [telemetry operations](usage.md#telemetry) require explicit
opt-in with `FLIGHTY_ALLOW_TELEMETRY=true`.

The 4.12.0-to-4.12.4 comparison found no removed, renumbered or retyped field in any
existing definition, no new or removed HTTP route, and no change to the
client-capability payload or websocket messages. The app bundle's build token
changed; if you configure `FLIGHTY_BUILD_TOKEN`, use one from the same app version
as the User-Agent. App-only changes are not reimplemented: a plain-HTTP reachability
probe, the connectivity monitor's response-header reads, new survey answer choices
(sent as strings through the existing survey action) and Passport gallery analytics.

## Flighty 4.12.5 additions

Build 4919 adds 19 message types and 10 enum types. It extends 12 existing
messages and one enum. The 127 new fields and 49 new enum values are additive.
The MCP recognizes 29 sync record variants and 50 sync actions. No additional
HTTP route or WebSocket message was verified.

### Forecasts and flight connectivity

| Message | Tag | Field and shape |
| --- | ---: | --- |
| `RemoteFlight` | 22 | `arrivalForecast` is an `ArrivalForecastProto` |
| `SyncResponseData` | 28 | `remoteConnectedFriendLiveActivitySetting` |
| `SyncResponseData` | 29 | `remoteFlightConnectivity` |
| `SearchResponseProto.Response` | 3 | `flightConnectivity` map |
| `GetSharingLinkResponseProto` | 6 | `flightConnectivity` map |
| `SharingSubscribeFlightResponseProto` | 4 | `flightConnectivity` map |
| `SubscribeFlightResponseProto` | 4 | One optional `flightConnectivity` record, including random subscriptions |

`list_flights` and `list_friend_flights` include `arrival_forecast` from the
embedded flight and `flight_connectivity` joined by flight ID. Both fields
retain their nested ProtoJSON names. When an expiry time is supplied, the
lists also report `arrival_forecast_expired`. They restore the proto3 defaults
`status: UNKNOWN` in an assigned state and `predictedPercent: 0` in a
predicted state. Missing states stay absent. Manual flights do not receive this join.
The same aircraft record can apply to several people tracking the same flight.
Deletion markers are filtered from the snapshot views. Raw endpoint tools
retain the response shapes in the table above.

- Forecasts include a snapshot ID, calculation and expiry times and ratings for
  `DAYS_7`, `DAYS_30` and `DAYS_60`. Each period carries its own start and end.
  Ratings cover early, on-time, 15/30/45-minute delay categories, cancelled,
  diverted and mean delay. Check `expiresAt` before treating a snapshot as current.
  `ArrivalForecastUpdateProto` carries either a replacement forecast or a clear flag.
- `RemoteFlightConnectivity` has one state at a time. `assignedAircraft` can
  report `YES`, `NO` or the default `UNKNOWN`, a tail number and observation
  counts. `predicted` carries a percentage and a route or subfleet basis,
  with optional sample and tail counts. A prediction is not a guarantee.
  Starlink is the only named provider. Quality tiers include high speed,
  standard and basic. Keep missing data distinct from a negative observation.
- `ClientCapabilitiesProto.Feature` recognizes `FLIGHT_CONNECTIVITY = 4`.
  The default header and device payloads still use the three features listed
  in [Transport](#transport), matching build 4919. On `get_flight` and
  `search_flights`, `include_connectivity=true` appends feature 4 to the header
  for that request alone. The query, body, account sync and device registration
  stay unchanged. There are no background lookups.
- `RemoteArrivalForecastFlightsResponse`, `ArrivalForecastSnapshotProto`,
  `ArrivalForecastUpdateProto` and `RemoteFlightConnectivityDetailResponse`
  are discoverable with `get_schema` and decodable using `proto.decode`.
  No standalone route is known for fetching observation pages or detail
  samples. The MCP does not construct speculative URLs for these types.

### Per-friend sync changes

| Tag | Action | Required input |
| ---: | --- | --- |
| 50 | `connectedFriendPushSettingResetAction` | `followedUserId` |
| 51 | `connectedFriendLiveActivitySettingResetAction` | `followedUserId` |
| 53 | `connectedFriendLiveActivitySettingChangeAction` | `followedUserId` and a boolean `enabled` |

Use the friend's UUID from `list_friends`. Both write paths require an
explicit `enabled` value for a change. The protobuf encoding omits the
default false value, so a disable still sends action 53. A reset uses its
own action. Tags 49 and 52 remain unused. Successful writes invalidate the
account cache. Read the preference back before considering another change.

### In-flight diagnostics

`inFlightConnectivityReportAction` remains tag 48. Its nested definitions add
the following fields. All are subject to the existing write and telemetry gates.

| Message under the report | Additions |
| --- | --- |
| `Counters` | `dnsProbesAttempted` (13), `dnsProbesSucceeded` (14) |
| `Reading` | `dnsProbe` (10) joins the reading oneof, with outcome, optional round-trip time and error code |
| `Reading.Connection` | `unsatisfiedReason` (19) distinguishes unavailable networks, denied access and inactive VPN |
| `Reading.Request` | `plainResponseKind` (23), `clientPrefix` (24), `edgeTcpRttMs` (25), `edgeQuicRttMs` (26) |
| `Reading.Ping` | `ttl` (11) |

The codec uses ZigZag `sint32` for `ForecastObservationProto.arrivalDelayMinutes`
and `Reading.DnsProbe.errorCode`. The same encoding also corrects four older
fields in the MCP, `Reading.Ping.errorCode` and the request fields `errorCode`,
`streamErrorDomain` and `streamErrorCode`. Callers still supply ordinary signed
integers. The MCP only encodes supplied reports and never collects measurements.

### Compatibility

The app's build token changed. Keep any optional build-token override paired
with the configured User-Agent. No token is bundled. The When to Leave request
and response schemas, Passport actions and Live Activity payloads remain
unchanged. Device-side differences are listed in [feature parity](feature-parity.md#device-only).
See [offline coverage](testing.md#flighty-4125-coverage) for validation limits.

## Account linking and TripIt

`POST /v1/user/link` uses the approving phone/account's bearer in Authorization
and the incoming approval token in protobuf field 1. The app routes
`flighty://login/approve?data=<approval-token>` into this operation. The initiating
token's issuance, alias/merge semantics and revocation behavior are unverified.
Do not use this route as a credential-export or token-rotation mechanism.

`GET /v1/external/tripit?token=<account-token>&onComplete=flighty://tripIt` is a
browser authorization flow. Use the app to start it. This server documents it
without generating a credential-bearing URL in an MCP result or following its
redirects. Ordinary HTTPS API tools cannot forward your bearer to another host.

## Websocket

`wss://websockets.flightyapp.com/ws` uses binary protobuf:

```text
FlightyWebsocketsClientMessage { registerSession { tokens: [<bearer>] } }
FlightyWebsocketsServerMessage { requestSync {} }
```

`wait_for_sync` waits once (maximum 30 seconds) and invalidates the local cache on
requestSync. It does not write account data or subscribe to flights. Its protocol
is mocked in the automated suite; it has not been used to validate mutations.

## Confidence and limitations

- The runtime preserves unknown response fields in memory but does not expose them
  as decoded JSON. `unknown_fields_present` / cache metadata reports that condition.
  Unknown/new fields require an updated schema; a successful parse is not proof
  every field is supported.
- ProtoJSON may omit scalar defaults, such as false booleans. Summaries apply
  defaults where appropriate. 64-bit integers follow ProtoJSON string conventions.
- Endpoints not validated against the live service may behave differently.
  The server may reject well-formed but semantically invalid requests.
- `register_anonymous_user` is a developer route, not login to an existing account.
  Returned authentication fields are redacted and do not replace the server's
  current credential. Use the app's own CloudKit export for an existing account.
- Telemetry is not submitted automatically, and devices are not registered automatically.
  [Telemetry submissions](usage.md#telemetry) are disabled by default.
- Core flight-management mutations have passed supervised live tests. Social
  features, account deletion and additional account/integration operations have
  not been live-tested; see [validation status](testing.md#live-validation-status).

Implementation references: [protobuf ProtoJSON](https://protobuf.dev/programming-guides/json/),
[protobuf wire encoding](https://protobuf.dev/programming-guides/encoding/), and
the [official Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk).

## Flighty 4.12.8 compatibility

The default User-Agent and the `app_contract` returned by `get_endpoint_catalog`
now identify build 4932. The [4.12.8 schema](../schemas/flighty/4.12.8-4932/schema.json)
matches 4.12.7 across all 281 messages and 101 enums. The MCP uses the same
requests, response types, pagination, capabilities and 50 sync actions.
Wi-Fi lookups still require a per-call opt-in by default.

The Passport customization controls operate on the device. The existing
`passportSharedAction` (tag 47) records a year and an optional event time.
`record_passport_shared` supplies the current time if omitted and requires
both writes and account writes. It never customizes, renders or sends a Passport.
See [offline coverage](testing.md#flighty-4128-coverage).

## Flighty 4.12.7 additions

Build 4929 adds four messages and one enum, and extends one message and one
enum. All 16 new fields and four new enum values are additive. The default
capabilities, request formats and set of tools are unchanged.

### Why a Wi-Fi estimate is missing

`RemoteFlightConnectivity.information` (tag 8) is a third alternative in
`state`, alongside `assignedAircraft` and `predicted`. The same decoder handles
[all five response shapes](#forecasts-and-flight-connectivity), including
account sync, polling, flight details, search and subscription replies.
`RemoteFlightConnectivity.Information` carries `provider` (1), optional
`qualityTier` (2), `reason` (3), optional `operatingAirlineId` (4) and
optional `aircraftTypeCode` (5).

| Reason | Meaning |
| --- | --- |
| `UNSPECIFIED` (0) | Flighty supplied an information record without a specific reason. |
| `NO_DETECTION_ON_TYPE` (1) | Flighty has no detection of the provider on that aircraft type. |
| `NO_PREDICTION_YET` (2) | Flighty has no prediction yet. |

Wi-Fi availability remains unknown for all three. Raw ProtoJSON can omit
a zero-valued reason. The two flight lists restore `UNSPECIFIED` only in
an existing `information` object. A missing state stays missing. Only
`predicted` carries a percentage. As in build 4919, only `get_flight` and
`search_flights` can request connectivity with `include_connectivity=true`.

### Flight-list banner metadata

`get_static_assets` recognizes `StaticAssetKindProto.FLIGHT_LIST_AD_GROUP`
(8) and returns the supplied metadata. The separate asset format is available
through `get_schema` and the Python decoder `proto.decode`.

| Message | Fields in tag order |
| --- | --- |
| `CMSFlightListAdGroupProto` | Optional `timestamp`, `free` and `comp` groups |
| `CMSFlightListAdGroupProto.Group` | `adLoad` (uint32) and repeated `ads` |
| `CMSFlightListAdGroupProto.Ad` | `adId`, `title`, `body`, optional `paywallStartScreen` and `weight` (double) |

The MCP does not fetch the asset URL, select a banner or record impressions.
