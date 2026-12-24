# Advanced usage

See the [README](../README.md) for requirements, token setup and installation.

## Token files

After a local installation, you can import the diagnostic attachment without
copying the token by hand:

```bash
flighty-token extract /path/to/CloudKit-Debug-Log.txt --output /absolute/path/to/token
```

Set `FLIGHTY_TOKEN_FILE` to that file's absolute path instead of `FLIGHTY_TOKEN`.
The importer stores the credential locally without printing it. MCP configuration
paths must be absolute; `~` and shell variables may not expand.

## Configuration

Additional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLIGHTY_DEVICE_ID` | omitted | Existing registered device ID; no automatic registration |
| `FLIGHTY_LOCALE` | `en_US` | Request locale |
| `FLIGHTY_USER_AGENT` | `Flighty 4.12.7 (4929) com.flightyapp.flighty` | Request client identifier |
| `FLIGHTY_BUILD_TOKEN` / `FLIGHTY_BUILD_TOKEN_FILE` | omitted | Optional app build credential. If used, match it to the User-Agent build. Choose one source and keep it private. |

Updating the server changes its default User-Agent. An explicit override
continues to apply after an upgrade. A header override leaves the compiled
schema and default capability list unchanged.

CLI flags `--transport`, `--host`, `--port` and `--path` override transport settings.
The API host is fixed to Flighty's HTTPS origin. Redirects are not followed and
tools cannot supply arbitrary destination URLs.

## Check in-flight Wi-Fi

Ask “Check my next flight for Starlink and tell me whether the result is a
prediction.” The assistant can use `list_flights` to find the flight, then
call `get_flight` with `include_connectivity=true`. For a schedule search,
pass the same option to `search_flights`. It defaults to `false` on every call.

Look up the flight ID in `data.flightConnectivity` for details or
`data.response.flightConnectivity` for search. An `assignedAircraft` record
describes the assigned plane. A `predicted` percentage estimates the likelihood
based on the route or subfleet. An `information` object explains a missing
estimate. For example, ask “Compare the Starlink predictions and tell me why
any estimates are missing.”

- `NO_DETECTION_ON_TYPE` means Flighty hasn't detected the provider on that aircraft type.
- `NO_PREDICTION_YET` means Flighty doesn't have a prediction yet.
- A missing record or an unspecified reason gives no further explanation.

Keep all of these results in the unknown category. Only report a percentage
from `predicted` or an explicit negative status from `assignedAircraft`.
These lookups work with writes and telemetry disabled.

## HTTP credentials

Supply `X-Flighty-Token` or `Authorization: Bearer` on each tool/resource request.
`X-Flighty-Token` takes precedence. HTTP never falls back to an environment account
token. Cache entries use a SHA-256 credential fingerprint so callers remain isolated.

Use `X-Flighty-Token` if a proxy uses `Authorization` for its own authentication.
This server is a credential relay, not an OAuth authorization server. Clients that
require OAuth discovery need a separate authentication gateway. Keep remote
instances behind HTTPS and an access boundary you control.

## Writes

Writes are enabled by default. To use read-only mode:

```bash
export FLIGHTY_ALLOW_WRITES=false
```

Mutation tools check this flag before sending requests. Destructive operations
also require explicit tool confirmation. Account deletion additionally requires
`FLIGHTY_ALLOW_ACCOUNT_DELETION=true` and the exact account ID as confirmation.
Leave that switch off for ordinary use.

`update_ticket` fetches current ticket data and preserves the other editable
booking, seat, cabin and flight-reason values. Flighty controls ticket timestamps
and may reset `created` during edits; no supported ticket-edit field preserves it.
Generic `apply_changes` and manual-flight edits send complete actions: omitted optional
fields can clear existing values. An interrupted write may have succeeded;
inspect current state before retrying. Writes are never retried automatically.

Sync mutation replies return a compact acknowledgment: `submitted_changes`,
`data.returned_record_counts`, `data.more_data`, `readback_required` and HTTP
metadata. Returned-record counts describe the server's response page, not the
number of applied edits. Full sync records and pagination cursors are omitted
to keep MCP replies small. Read the affected notes/tickets/flights back with
the read tools to verify the saved values before attempting another write.

## Telemetry

This server has no telemetry of its own. It contacts only Flighty, and only when a
tool or resource is used. Some Flighty operations exist to upload the app's
telemetry. The tools can submit them, and that is allowed by default. To refuse
all of them:

```bash
export FLIGHTY_ALLOW_TELEMETRY=false
```

The setting covers every telemetry submission the server supports:

| Operation | Uploads |
| --- | --- |
| `apply_changes` with `inFlightConnectivityReportAction` | In-flight diagnostics including DNS results, HTTP response classification, client prefix, edge timings, ping TTL, network path, Wi-Fi details and battery |
| `apply_changes` with `metricKitRawReportAction` or `metricKitCompressedReportAction` | Apple MetricKit performance and diagnostic reports |
| `submit_attribution` | An Apple Search Ads attribution token |

With the setting off, these are refused before any request is made, and a batch
that contains one is refused whole. Reads, writes and feedback you write yourself,
such as flight data reports, search feedback and survey answers, are unaffected.
The server never submits telemetry by itself; it is sent only when a tool call asks
for it. Request headers that identify the client (User-Agent, client capabilities
and `X-Flighty-Sent-At`) are part of the protocol and are always sent.

Reading flight connectivity or arrival forecasts works independently of this
setting. The server never performs DNS or captive portal probes.

`sync_account` reports the current setting as `telemetry_enabled`, and
`get_endpoint_catalog` lists the covered operations under `telemetry`.

## Request pacing

Read-only account refreshes within 60 seconds reuse the last complete snapshot,
including explicit refresh requests. Results report `cache.refresh_limited`.
Pagination pages are downloaded together. Successful writes and sync notifications
invalidate the snapshot; ticket edits fetch fresh state before merging changes.
Search quota responses and HTTP 429 are reported without automatic retries.
There is no invented requests-per-minute allowance or background polling loop.

## Flighty Friends

Flighty Friends are the people you've connected with in the app, often family.
When they share their flights with you, the app shows them in your flight list
and on the map. Two read-only tools show the same data:

- `list_friends` lists each friend: name and user ID, whether they share their
  flights with you and you with them, manage-access grants in each direction,
  your alert settings for them, and how many flights they share (upcoming and total).
  When available, `live_activity` shows `enabled` and `uses_general_preference`.
  An absent preference means its value is unknown.
- `list_friend_flights` lists those flights. Pass `friend` (a first name, full
  name, part of a name, or user ID) for one person, or omit it for everyone. Like
  the app's friend filter, it shows upcoming flights by default; use `when="past"`
  or `when="all"` for their history. The other filters match `list_flights`.

Each flight includes `friend` (user ID and names), `friend_is_traveling` (false
when they track the flight for someone else) and `alert_tier` (your alert setting
for that flight, if you set one). If a friend has hidden their flights from you,
`list_friends` shows `sharing_with_you: false` and none of their flights are
listed. If a name matches several friends, the error lists them. For live status
of one of their flights, pass its `id` to `get_flight`.

Friends' flights stay out of `list_flights`, which lists only your own account's
flights, and the flight-editing tools change only your own flights. A flight you
and a friend both track appears in both lists. Friends' data comes from the same
account sync as yours, so these tools make no extra requests. Apple and iCloud
identifiers and delegated credentials in friend records are never returned.

Example questions:

- “What are my friends' upcoming flights?”
- “When does Alex fly next?”
- “Which of my friends flew to Tokyo last year?”

### Changing a friend preference

Use the exact `user_id` from `list_friends` as `friend_user_id`. For example,
this synthetic call resets your Live Activity preference for one friend.

```json
{
  "tool": "change_friend_setting",
  "arguments": {
    "friend_user_id": "40000000-0000-4000-8000-000000000001",
    "action": "reset_live_activity"
  }
}
```

| Action | Effect on your preferences |
| --- | --- |
| `enable_live_activity` | Turn on Live Activities for that friend |
| `disable_live_activity` | Turn off Live Activities for that friend |
| `reset_live_activity` | Follow your general Live Activity preference again |
| `reset_push` | Follow your general push preference again |

These writes require `FLIGHTY_ALLOW_WRITES=true`. They affect your preferences
for the selected friend and leave their flights alone. Confirm the result
using `list_friends` after the acknowledgment. The same
[three actions](api.md#per-friend-sync-changes) are available in `apply_changes`.
Use existing friend invite tools or advanced actions for other changes.
Social mutations have offline test coverage only.

## Data and resources

Resources return up to 200 records. Use tool pagination for longer listings.
Tokens, push tokens, invitation secrets, receipts and avatar-upload bytes are
redacted from decoded results. Known avatar downloads return base64 and MIME type.
Account state and tokens are kept in memory, not persisted by the server.

The [API guide](api.md) describes payloads and limitations. See [testing](testing.md)
for offline checks, live-validation coverage and the optional read-only live
check. Authorize and supervise any live write test.
