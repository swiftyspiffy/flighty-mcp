# Advanced usage

See the [README](../README.md) for requirements, token setup and installation.

## Token files

After a local installation, you can import the diagnostic attachment without
copying the token by hand:

```bash
flighty-token extract /path/to/CloudKit-Debug-Log.txt --output /absolute/path/to/token
```

Set `FLIGHTY_TOKEN_FILE` to that file's absolute path instead of `FLIGHTY_TOKEN`.
The importer writes an owner-only file without printing the token. Keep it
outside the repository. MCP configuration paths must be absolute because
`~` and shell variables may not expand.

## Replacing a token

If your token or diagnostic attachment was exposed, follow the
[exposure guidance](../README.md#if-your-token-or-attachment-was-exposed)
first. Changing a local setting does not revoke the old token at Flighty.

When you have a replacement account token, update each connection that
used the previous one.

- **Local or Docker stdio** — Update `FLIGHTY_TOKEN` in the MCP client's
  private environment settings. If you use `FLIGHTY_TOKEN_FILE`, replace
  the contents of that file instead. To import from a new diagnostic
  attachment, repeat the [extraction command](#token-files) with `--force`
  only after confirming the output path. Restart the MCP client so it
  launches the server with the updated credential.
- **HTTP** — Update the client's `X-Flighty-Token` header or the Flighty
  bearer token in `Authorization`, then reconnect. If both headers are
  present, `X-Flighty-Token` takes precedence. Leave any separate proxy
  credentials unchanged.

A successful read such as `list_flights` confirms the connection works
with its current credential. It cannot establish whether the old token
still works.

## Configuration

Additional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLIGHTY_DEVICE_ID` | omitted | Existing registered device ID; no automatic registration |
| `FLIGHTY_LOCALE` | `en_US` | Request locale |
| `FLIGHTY_USER_AGENT` | `Flighty 4.12.8 (4932) com.flightyapp.flighty` | Request client identifier |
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

## Tool groups

Set `FLIGHTY_TOOL_GROUPS` in the server environment to reduce the number of
tool descriptions sent to your assistant. Leave it unset or use `all` to
keep every tool allowed by your permissions. The two local helpers,
`get_schema` and `get_endpoint_catalog`, are always available.

| Group | Tools included |
| --- | --- |
| `flights` | List flights, search schedules, check status and Wi-Fi, look up airlines, airports and metro areas |
| `management` | Find, add, archive, edit and delete flights, update tickets and notes, look up aircraft and start Live Activities |
| `airports` | Search airports, check airport status and boards, view maps and radar layers |
| `friends` | List friends and shared flights, manage alerts, invitations and sharing links |
| `planning` | Find flights, estimate when to leave, check holidays and manage departure plans |
| `account` | Read account records, manage profiles, devices and linked accounts, import or export data |
| `advanced` | Read sync records, wait for updates, inspect static assets, submit sync changes and attribution |

Use these settings for a read-only assistant with nine tools.

```dotenv
FLIGHTY_TOOL_GROUPS=flights
FLIGHTY_ALLOW_WRITES=false
```

For flight edits and airport boards as well, choose the following groups
with the default write permissions.

```dotenv
FLIGHTY_TOOL_GROUPS=flights,management,airports
```

Groups share lookups needed to find IDs. For example, `airports` includes
`search_airports` even when selected alone. Each tool appears only once.
Names are case-insensitive and spaces around them are ignored. Unknown or
empty names and mixing `all` with other groups prevent startup.

Groups control which named tools clients can list and call. MCP resources
are unchanged. Tools such as `get_account_records` and `apply_changes` span
several features. Use [write permissions](#writes) to restrict mutations.
Selecting a group never grants a permission or skips confirmation.

After a change, restart the server and refresh tools. For example, to see
friends' flights while keeping `flights`, set `FLIGHTY_TOOL_GROUPS=flights,friends`.
Reading shared flights works with writes disabled. A hosted server's
selection applies to every caller.

## Writes

Ordinary writes are enabled by default. Set `FLIGHTY_ALLOW_WRITES=false` to
block **all** changes, including actions with a separate opt-in. Read-only
mode still supports searches, flight and friend lists, Wi-Fi lookups and plan
previews. The server advertises only tools available with the current settings.

### When a tool is missing

Ask the assistant to check `get_endpoint_catalog`. This local lookup works
without an account token. `tool_groups` shows the selection and group
membership, and `write_flags` shows the configured permissions.
`disabled_tools` gives settings for each hidden tool, preserving the current
groups when suggesting an addition.
`sync_permissions` lists the flags for each advanced action. For a plan
deletion use `plan_delete_flags`. The server also sends the current settings
during MCP initialization. A call from a client with an outdated tool list
returns instructions if the operation has been disabled.

For example, to delete a flight from a read-only installation, either delete it
in Flighty or enable both settings in the MCP server environment. If you
selected specific groups, include `management` for `delete_flight`.

```dotenv
FLIGHTY_ALLOW_WRITES=true
FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true
```

The second flag also permits other destructive operations, including bulk
flight deletion. Confirmation is still required. For a one-time change, restore
your previous settings afterward. Restart the MCP server and refresh the client's
tools after each configuration change. For Docker stdio, pass each setting into
the container as shown in the [Codex](chatgpt-codex.md#adding-and-editing-flights)
and [Claude](claude.md#adding-and-editing-flights) guides. A hosted server's
owner controls these settings for **all** callers.

Agents should explain the missing permissions and their scope, offer the
in-app alternative and get explicit approval before changing configuration.
A request to delete a flight alone does not authorize changing server settings.

### Permission combinations

Every write requires `FLIGHTY_ALLOW_WRITES=true`. The following flags default
to `false`. If an operation spans categories, all applicable flags are required.

| Additional setting | Examples |
| --- | --- |
| None | Add or archive a flight, edit a ticket or note, save or disable a departure plan, change your alerts for one friend |
| `FLIGHTY_ALLOW_DESTRUCTIVE_WRITES` | Delete one or more flights, a departure plan or a favorite airport |
| `FLIGHTY_ALLOW_SOCIAL_WRITES` | Create a share link, subscribe to shared flights, invite a friend or change sharing permissions |
| `FLIGHTY_ALLOW_ACCOUNT_WRITES` | Change a profile or global notifications, register a device, request an export, upload location or a receipt |
| Social and destructive | Revoke a friendship |
| Account and destructive | Remove a profile photo, disconnect TripIt, remove a forwarding address, link accounts, run a calendar or bulk import |
| `FLIGHTY_ALLOW_TELEMETRY` | Submit [app diagnostics or attribution](#telemetry) |
| `FLIGHTY_ALLOW_ACCOUNT_DELETION` | Delete the account. This independent switch also requires exact account ID confirmation |

See the full [endpoint](endpoints.md) and [sync action](sync-actions.md) tables.
`apply_changes` (in `advanced`) and `change_when_to_leave_plan` (in `planning`)
support ordinary edits. The server checks the specific actions before sending
a request.
If any action is disallowed, the entire batch is refused. Destructive actions
require confirmation even after opt-in. `delete_flight` requires the exact
flight ID and destructive sync batches require `confirm_destructive=true`.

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
telemetry. These submissions are disabled by default. To permit explicit
submissions, enable writes and set the following variable.

```bash
export FLIGHTY_ALLOW_TELEMETRY=true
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

`sync_account` reports effective permissions after applying the main write
switch, including `telemetry_enabled`. `get_endpoint_catalog` lists the covered
operations under `telemetry`.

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
