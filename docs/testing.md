# Testing

## Offline suite

`uv run pytest` uses synthetic UUIDs, example.invalid addresses, made-up flight
data and programmatically assembled fake JWTs. No fixture comes from an actual
account. All upstream HTTP traffic is intercepted by RESPX; an unregistered route
fails rather than reaching the internet. Websocket access is denied unless a test
explicitly replaces it with an in-memory socket.

The suite checks independent protobuf wire fixtures, every supported mutation tag,
exact headers/bodies, caller isolation, safe error handling, pagination limits,
deletion-marker handling, caches, current-state ticket merges, file permissions,
credential import, MCP discovery/resources and HTTP credential propagation. Mocked
mutation success proves local behavior, not Flighty's current backend semantics.

Permission tests check all 50 sync action classifications, independent opt-ins,
read-only precedence, mixed batches and both symbolic and numeric plan deletion.
The stdio handshake verifies filtered tool discovery and the guidance returned
for a cached tool call without credentials.

### Flighty 4.12.8 coverage

The suite checks the README, endpoint catalog, default User-Agent and runtime
schema against the supported build and its archived snapshot. The 4.12.7 wire
fixtures still apply. A Passport share event in a mixed sync batch blocks the
entire batch before any request when account writes are disabled.

The 4.12.8 checks were offline. The live results below describe earlier builds.

### Flighty 4.12.7 coverage

Independent wire fixtures check the third connectivity state, both specific
reasons, presence of empty optional fields and rejection of conflicting states.
Mocked responses cover flight details, search, polling, both subscription
formats and account sync. Personal and shared lists preserve the distinction
between a missing state and an unspecified reason without modifying cached
records. The suite checks the symbolic asset kind, both banner groups, repeated
ads, double-precision weights and schema discovery without following asset URLs.

### Flighty 4.12.5 coverage

The 4.12.5 (4919) regression checks cover independent wire bytes for the
new tags, ZigZag signed values, optional zeros and oneof conflicts. Synthetic endpoint replies exercise maps versus
single connectivity records, forecast snapshots and the two new sync variants.
Multi-page tests cover shared and manual flights, deletion markers, caller-owned
preferences, cache reuse and account resources. Intercepted writes cover all
three friend actions, including disable versus reset, invalid batches and
disabled writes. Disabling telemetry still permits reading connectivity.

Intercepted flight details and search requests verify that only an explicit
`include_connectivity=true` adds feature 4 to the header. The next default
request uses the original header. The request body and query stay unchanged.

Read-only live checks on one account returned arrival forecasts in account
sync and Starlink predictions in flight details and search with feature 4
enabled. Availability varies by flight. The new friend-setting actions have
only been tested offline.

## Live validation status

Core flight-management functionality passed supervised live tests on disposable
flights, with saved values read back after changes:

- Add a regular flight and delete it.
- Create and edit notes.
- Edit seat and booking reference while preserving other editable ticket values.
- Switch between My Flight and friends, then archive and unarchive.
- Create, edit and delete a manual flight.

Final verification confirmed both disposable flights were absent and every
original flight remained. Flighty may reset a ticket's server-managed `created`
timestamp during editing; preservation applies to editable fields.

Social changes (friend invites and friend settings) and account deletion have not
been live-tested; reading Flighty Friends has (below). Other operations
with automated/mock coverage only include random-flight additions, imports,
export requests, live activities, account creation/linking, device registration,
receipt uploads, attribution, promotions and year-in-review updates. Advanced
sync actions beyond those core edits and the planner cases below have not been
individually live-tested.
Automated coverage does not establish that the live backend accepts every operation.

Live validation of Flighty Friends on 2026-12-09 passed on one authorized account
with several connected friends, through a deployed server. `list_friend_flights`
with `when="all"` returned exactly the regular and manual flight records the
account sync held for those friends, matched by ID. The sync held no other users'
flights, `list_flights` still returned only the account's own flights, a friend
filter by first name resolved, and `get_flight` returned details for a friend's
flight. None of the friends had upcoming flights at the time. No friend had
granted manage access, so those fields remain unverified. No changes were sent.

Live validation on 2026-11-12 passed on one authorized account: ordinary flight
reads, saved plans, departure holidays, a driving preview, Schengen flags and the
2026 statistics distribution listing/decoder. The distribution decoded without
unknown fields, including 13 global metrics and airline/airport thresholds.

On a disposable upcoming regular flight, a new UUID plan ID was accepted for a
manual plan. Complete-input saves changed the travel buffer and reminder flag;
the derived leave time matched the expected arithmetic. REQUEST_REFRESH was
accepted for that manual plan, DISABLE produced STOPPED, and DELETE removed it
from normal reads. The test plan and flight were deleted. Final verification
preserved every original flight and plan, including the original plan settings.

The successful driving preview used a typed coordinate origin (CURRENT_LOCATION,
UNKNOWN_DESTINATION quality, timezone/country/accuracy), an airport destination
and departure context, with nativePreview omitted. A fabricated MANUAL-origin
payload and a verbatim saved app-state payload returned HTTP 400. Those input
shapes are not interchangeable with a server preview request.

These results cover one account. Avatar removal, Passport share events, traffic
simulation/reset, automatic traffic-alert delivery and actual notification delivery
remain untested. No live responses or credentials were added to test fixtures.

Live validation of the 4.12.4 contract on 2026-12-09 passed on one authorized
account. The server returned HTTP 200 to the 4.12.4 User-Agent on all 35 requests.
All 33 account-sync requests, including multi-page bodyless downloads and three
change batches, carried `X-Flighty-Sent-At`; the flight search and subscription
did not. A disposable upcoming regular flight was added as a tracked flight, given a
note, had the note cleared, and was removed, with each step read back. Final
verification found every original flight, ticket and plan unchanged. No
connectivity report was submitted; the `FLIGHTY_ALLOW_TELEMETRY` switch is covered
by offline tests.

Clearing a note leaves an empty note record, and removing the flight does not
delete it; no sync action deletes note records. For disposable-flight write tests,
prefer archive/unarchive or My Flight toggles, which leave no record after removal.

## Read-only live check

```bash
export FLIGHTY_TOKEN_FILE=/absolute/path/to/private-token
uv run python scripts/smoke_test.py
```

This script hard-codes writes and account deletion off, independent of environment
flags. It performs only a bodyless account download, GET flight details and GET
mini airport status. It prints operation status and counts, never credentials or
personal flight details. It is not part of CI and should only run on your own
account or one you have explicit permission to access.

Do not record real responses as fixtures, paste them into issues, or commit live
test output. Synthetic tests must remain self-contained when the repository is
made public.

## Container

Build locally with `docker build -t flighty-mcp .`. The image has no credentials.
Its health check performs an MCP initialize handshake against the container's
loopback interface and never contacts Flighty's API. CI checks image construction
and CLI startup; the HTTP transport also has an in-process ASGI protocol test.

## Supervised mutation testing

No live mutation should run until a user is present and explicitly authorizes a
specific action on a specific test record. A test should describe the existing
state, intended change and restoration strategy first. Never use account deletion,
bulk deletion, account linking, receipt upload or device registration as smoke tests.
The read-only smoke script does not contain a mutation-test mode.
