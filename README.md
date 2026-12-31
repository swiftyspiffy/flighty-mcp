# ✈️ flighty-mcp

<!-- mcp-name: io.github.swiftyspiffy/flighty-mcp -->

[![CI](https://github.com/swiftyspiffy/flighty-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/swiftyspiffy/flighty-mcp/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
[![PyPI version](https://img.shields.io/pypi/v/flighty-mcp?logo=pypi&logoColor=white)](https://pypi.org/project/flighty-mcp/)
[![Docker image](https://img.shields.io/badge/GHCR-Docker_image-blue?logo=docker&logoColor=white)](https://github.com/swiftyspiffy/flighty-mcp/pkgs/container/flighty-mcp)
[![Search the MCP Registry](https://img.shields.io/badge/MCP_Registry-Flighty_MCP-24292f)](https://registry.modelcontextprotocol.io/?q=io.github.swiftyspiffy%2Fflighty-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

![Windows](https://img.shields.io/badge/Windows-supported-0078D6?logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0yIDJoOXY5SDJ6bTExIDBoOXY5aC05ek0yIDEzaDl2OUgyem0xMSAwaDl2OWgtOXoiLz48L3N2Zz4%3D)
![macOS](https://img.shields.io/badge/macOS-supported-000000?logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-supported-FCC624?logo=linux&logoColor=black)

**Schema Support:** Flighty 4.12.8 (build 4932)

An unofficial MCP server for [Flighty](https://flighty.com). Let your AI assistant
read your flights and the flights your Flighty Friends share with you, search
schedules and airports, and manage your tracked flights.
Works locally or in Docker, over stdio or streamable HTTP.
See [Python installation](#local-without-docker) for PyPI releases and the latest source.

**Does NOT require macOS. Runs on any OS, including Windows, Linux and macOS.**

**Flighty does NOT need to be open or running.** Once you have your account token,
the MCP connects directly to Flighty's servers.

Not affiliated with or endorsed by Flighty. **On `main`, Docker `latest` and
v0.4.0 or later, ordinary edits are enabled by default. Deletion, sharing,
account changes and telemetry require opt-in.**
[Version 0.3.0 has different defaults](#local-without-docker).

## See it in action

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/next-flight.png">
  <img src="docs/images/next-flight.gif" width="760" alt="A fictional Seattle to Boston flight leaves at 8:15 AM Pacific. Flighty predicts Starlink but has no confirmation for the assigned aircraft.">
</picture>

<details>
<summary>What happens if I ask to delete a flight in read-only mode?</summary>

<img src="docs/images/read-only.png" width="760" alt="The assistant checks the local permissions, leaves the flight unchanged and suggests removing it in Flighty.">

[How deletion permissions work](docs/examples.md#ask-to-delete-a-flight-in-read-only-mode)

</details>

[Read the walkthrough and try more prompts](docs/examples.md) · [How it connects](#how-it-connects)

## ✅ Requirements

- **Windows, Mac, or Linux machine with Docker** for the recommended setup, or with
  **Python 3.11+** for a local install.
- **Flighty on iPhone or Mac** to get your account token.

## 🚀 Features

| | Feature |
| --- | --- |
| ✈️ | List upcoming, past, archived and manual flights; filter by route or date |
| 👥 | See shared flights and manage your alert and Live Activity preferences for each Flighty Friend |
| 🛬 | Read arrival forecasts for the last 7, 30 and 60 days when Flighty supplies them |
| 📶 | Check a plane’s Wi-Fi status, see a prediction or find out why an estimate is missing |
| 🔍 | Search flights, airports, airlines and aircraft |
| 📡 | Check flight details, airport boards, status and radar data |
| 📝 | Manage tracked flights, notes, seats, bookings and manual entries |
| ⏱️ | Preview departure travel estimates and read/manage When to Leave plans |
| 🧩 | 58 tools in total, 40 enabled by default and 28 in read-only mode. Supports 50 sync actions and 382 protobuf definitions |
| 🔐 | Use a local token file or supply credentials per HTTP request. See [token security](#token-security). |
| 🐳 | Public, ready-to-run Docker image for Intel/AMD and Apple Silicon |

Core flight-management features have been live-tested, including creation,
editing, archiving and deletion of regular and manual test flights, and reading
Flighty Friends and their shared flights. Social changes (friend invites and
settings) and account deletion have not been live-tested. Additional account and
integration features also have automated/mock coverage only; see
[test coverage](docs/testing.md#live-validation-status).

### Flighty 4.12.8 support

Build 4932 uses the same 382 protobuf definitions as 4.12.7. No changes
to your tool settings or prompts are required. Passport map styling and
sharing controls stay in the iOS app. See the
[compatibility notes](docs/api.md#flighty-4128-compatibility) and
[example prompts](docs/releases/v0.4.1.md).

As in 4.12.7, `get_static_assets` recognizes flight-list promotion metadata.
The MCP does not download or display promotions.

### Checking in-flight Wi-Fi

**“Check my next flight for Starlink. If there's no prediction, does Flighty say why?”**

Flighty can explain that it hasn't detected the provider on this aircraft
type or that it doesn't have a prediction yet. Wi-Fi availability is **unknown**
in both cases. The MCP keeps these explanations separate from a 0% prediction
and an assigned aircraft with a reported “no.”

**Wi-Fi lookups are off by default**, matching Flighty iOS 4.12.8. Ask about
Wi-Fi or Starlink to opt in for one `get_flight` or `search_flights` call
with `include_connectivity=true`. Flight lists show any explanations already
synced for you or your Flighty Friends. These reads leave your settings alone
and send no diagnostics.

See the [Wi-Fi response details](docs/api.md#why-a-wi-fi-estimate-is-missing)
and [test coverage](docs/testing.md#flighty-4127-coverage).

### More things to ask

| Ask your assistant | What the MCP can return or change |
| --- | --- |
| “How often has this flight arrived late in the past 30 days?” | `list_flights` and `list_friend_flights` include `arrival_forecast` when available. The breakdown covers early and on-time arrivals, three delay categories, cancellations and diversions. |
| “Check my next flight for Starlink. Is it confirmed or predicted?” | Flight details and search can return the assigned aircraft’s reported status or a prediction based on the route or subfleet. |
| “Which friends have Live Activities enabled?” | `list_friends` shows `live_activity.enabled` and whether the setting follows your general preference, when available. |
| “Reset my push alerts for Alex to the general preference.” | `change_friend_setting` resets push alerts or Live Activities independently. It can also explicitly enable or disable Live Activities for one friend. This changes your settings. |

Flighty decides which data to send. A missing forecast or Wi-Fi record means
**unknown**. When Flighty supplies an expiry time, the flight lists flag
stale forecasts with `arrival_forecast_expired`.

## ⚡ Quickstart: AI first

Give your agent the following prompt:

```text
Install and configure flighty-mcp for my MCP client on this computer:
https://github.com/swiftyspiffy/flighty-mcp

Read the README and the guide for my client first. Detect my operating system
and use commands appropriate for Windows, macOS, or Linux. Ask which MCP client
I use if it is unclear.

Prefer the prebuilt ghcr.io/swiftyspiffy/flighty-mcp:latest image if Docker is
available. Otherwise, follow the README's local Python instructions. Use a
PyPI release published by swiftyspiffy/flighty-mcp or the repository's source
archive in an isolated Python 3.11+ environment. Explain any differences in
permission defaults before setup. Do not clone or build the Docker image.

Preserve my existing MCP settings. Guide me through saving the Flighty diagnostic
attachment locally. Ask for its file path only. Never ask me to paste the token
or upload the attachment to chat. Import the token locally without displaying it,
logging it or committing it. Keep the defaults for new installations. Never
enable additional permissions without my explicit approval.

Verify the connection and list my upcoming flights using read-only tools.
If software is missing or my client requires a hosted connection, explain the
next setup step instead of claiming installation is complete.
```

Your agent can handle the computer setup. You'll still need Flighty on your
iPhone or Mac to get the account token. The steps below also work for manual setup.

### 1. Get your Flighty token

**Keep the token and the diagnostic attachment private.** Either can give
someone access to your account, even if your MCP server is read-only.
See [token security](#token-security) if you shared either by mistake.

On your iPhone:

1. Open a flight and scroll down its details page to **Report Data Issue**.
2. **Press and hold that standalone button for about one second.** Use the button
   on the page, not the item inside the flight’s menu.
3. Choose **Apple Mail** if prompted. Find **CloudKit-Debug-Log.txt** in the draft.
4. Transfer the attachment privately to your computer if possible. The email
   method shown below leaves copies in your mailbox. If you use it, replace
   the support recipient with your own address before sending.
5. Open the file in a text editor and find **`Current token:`**. Copy just the long
   value after the colon, without spaces or quotation marks.

[![Six-step illustrated guide to getting your Flighty token](docs/images/flighty-token-guide.png)](docs/images/flighty-token-guide.png)

The regular Settings → Help email usually includes only app logs. These steps
were verified with Flighty 4.11.1; the shortcut may change.

### 2. Connect your AI app

Flighty MCP is published as a public Docker image,
`ghcr.io/swiftyspiffy/flighty-mcp:latest`, for Intel/AMD and Apple Silicon. There is
nothing to build and no GitHub account is needed. Install and open
[Docker Desktop](https://www.docker.com/products/docker-desktop/), then follow your
app's guide in [Using the MCP](#using-the-mcp). Any other MCP client that takes a
JSON configuration can use:

```json
{
  "mcpServers": {
    "flighty": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i", "--no-healthcheck",
        "-e", "FLIGHTY_TOKEN",
        "ghcr.io/swiftyspiffy/flighty-mcp:latest",
        "--transport", "stdio"
      ],
      "env": {"FLIGHTY_TOKEN": "PASTE_YOUR_FLIGHTY_TOKEN_HERE"}
    }
  }
}
```

Docker downloads the image automatically the first time; keep Docker running
while you use Flighty MCP. `latest` follows every tested change on `main`. To stay
on one build, replace `latest` with that build's `sha-<commit>` tag. Without
Docker, use the [Python install](#local-without-docker) instead.

**Upgrading an existing installation.** For Docker stdio, run
`docker pull ghcr.io/swiftyspiffy/flighty-mcp:latest` and restart your MCP
client. For PyPI, run `uv tool upgrade flighty-mcp`. If you pinned a version,
update the pin first. For a source archive, repeat the install command with
`--force`. Check `get_endpoint_catalog` for
`app_contract` equal to `4.12.8 (4932)`. If you override the User-Agent or
supply a build token, see [version settings](docs/usage.md#configuration).

### 3. Try it

Ask **“Show my upcoming flights,”** **“What are my friends' upcoming flights?”** or
**“Find my flights from Seattle last year.”**
Reading and ordinary edits work immediately. Changes should follow your explicit request.

## 📦 Other installation options

### MCP Registry

Starting with v0.4.0, look for [`io.github.swiftyspiffy/flighty-mcp`](https://registry.modelcontextprotocol.io/?q=io.github.swiftyspiffy%2Fflighty-mcp)
in clients that support the official MCP Registry. Choose PyPI (`uvx`) or
Docker. Both run locally over stdio. Enter [your token](#1-get-your-flighty-token)
in the client's private `FLIGHTY_TOKEN` field. Keep it out of chat.
For read-only access, set `FLIGHTY_ALLOW_WRITES=false` in the server environment.

### Local, without Docker

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use
Python 3.11 or later. Choose a versioned release or the latest source.

**PyPI releases.** Check the [published versions](https://pypi.org/project/flighty-mcp/#history)
and verify that the file provenance points to `swiftyspiffy/flighty-mcp`.
Run the following command to install the latest published release.

```bash
uv tool install flighty-mcp
```

To pin a published release, replace `VERSION` in `uv tool install "flighty-mcp==VERSION"`
with its version number. For a client that launches tools with `uvx`, use
`"command": "uvx"` and `"args": ["flighty-mcp@VERSION"]` in the configuration below.

**Version 0.3.0** matches the [original GitHub release](https://github.com/swiftyspiffy/flighty-mcp/releases/tag/v0.3.0).
It predates tool groups and granular write permissions. Writes and explicitly
requested Flighty telemetry submissions are enabled by default. Set
`FLIGHTY_ALLOW_WRITES=false` for read-only use or `FLIGHTY_ALLOW_TELEMETRY=false`
to block telemetry while keeping edits enabled.

**Latest source.** To get changes on `main` before they reach PyPI, install
the GitHub archive directly.

```bash
uv tool install "flighty-mcp @ https://github.com/swiftyspiffy/flighty-mcp/archive/refs/heads/main.zip"
```

Both install commands provide `flighty-mcp` and `flighty-token`.
For clients using JSON configuration, use the token you copied above.
For Codex, follow the local-install option in its [app guide](docs/chatgpt-codex.md).

```json
{
  "mcpServers": {
    "flighty": {
      "command": "flighty-mcp",
      "env": {"FLIGHTY_TOKEN": "PASTE_YOUR_FLIGHTY_TOKEN_HERE"}
    }
  }
}
```

No repository checkout needed. If your AI app cannot find `flighty-mcp`, use its
full path; `uv tool dir --bin` shows the folder containing it.

### Docker with an HTTP connection

For MCP clients that accept a server URL and custom headers, run:

```bash
docker run -d --name flighty-mcp -p 127.0.0.1:8000:8000 ghcr.io/swiftyspiffy/flighty-mcp:latest
```

In your client, use:

| Setting | Value |
| --- | --- |
| Server URL | `http://127.0.0.1:8000/mcp` |
| Header name | `X-Flighty-Token` |
| Header value | Your Flighty token |

## How it connects

```mermaid
flowchart LR
    localClient["Local MCP client"] <-->|stdio| server["flighty-mcp"]
    httpClient["HTTP client"] <-->|Streamable HTTP| server
    server <-->|Protobuf over HTTPS| api["Flighty API"]
```

For a flight lookup, the client calls a tool on `flighty-mcp`. The server
checks which tools and actions are allowed, then reads a cached snapshot
or requests data from Flighty. Your assistant uses the result to answer you.

- **stdio** — The server reads `FLIGHTY_TOKEN` or a [local token file](docs/usage.md#token-files).
- **HTTP** — The client sends a token in the headers of each request. The
  server ignores any account token set on the container. For a server on
  another computer, use [HTTPS](docs/usage.md#http-credentials).

Keep the token out of chat and tool arguments.

## Token security

Treat your Flighty account token like a long-lived password. Anyone with a
valid token may be able to read or change your flights directly through
Flighty's API. Read-only mode and other permissions apply only to requests
through this MCP server.

Keep the token and `CloudKit-Debug-Log.txt` out of chat, screenshots, logs,
Git and issue reports. For local installs, the [token file helper](docs/usage.md#token-files)
can import the token without printing it. Remove unneeded copies of the
attachment after setup, including mail drafts and sent messages. For hosted
connections, use HTTPS and choose a server you trust with your account token.

### If your token or attachment was exposed

1. Remove the exposed copy wherever you can. Assume anyone who had access
   may still have a copy.
2. In Flighty, open **Settings → Send Feedback** to contact
   [Flighty support](https://flighty.com/help). Explain what happened and ask
   whether they can invalidate the exposed token and issue a replacement.
   Leave out the token and attachment.
3. If you receive a replacement, [update each connection](docs/usage.md#replacing-a-token)
   that used the old token.

**Revocation and rotation.** Flighty does not publicly document a self-service
way to revoke or rotate this account token. The MCP cannot invalidate it.
Extracting the current token again may return the same value. Even if the
value changes, treat the exposed token as potentially valid until Flighty
confirms otherwise.

## Using the MCP

Choose your app for step-by-step setup:

| App | Guide |
| --- | --- |
| ChatGPT / Codex | [Desktop, Codex and ChatGPT web setup](docs/chatgpt-codex.md) |
| Claude | [Claude Desktop and Claude Code setup](docs/claude.md) |

Once connected, ask naturally:

- **“Use Flighty to show my upcoming flights.”**
- **“Find my flights from Seattle last year.”**
- **“When does Alex fly next?”** (Alex being one of your Flighty Friends)
- **“Find Seattle-to-Portland flights next Friday, but don't add anything.”**

Reading, searching, adding and editing work by default. Check the date and flight
number before approving a change.

## ⚙️ Configuration

Adding flights, updating seats and notes, archiving flights and changing your
own alerts for a friend work by default. Set `FLIGHTY_ALLOW_WRITES=false` for
read-only access. This overrides every other permission.

**Want fewer tools?** Set `FLIGHTY_TOOL_GROUPS=flights` for nine tools covering
flight history, searches, status, Wi-Fi and local help. Combine groups with
commas, for example `FLIGHTY_TOOL_GROUPS=flights,management,airports`.
Leave it unset for the full list allowed by your permissions.
See [tool groups](docs/usage.md#tool-groups) for all seven choices.

**Missing a tool?** Ask your assistant to check `get_endpoint_catalog` for the
required settings. For example, `delete_flight` is in `management` and requires both
`FLIGHTY_ALLOW_WRITES=true` and `FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true`, plus
confirmation of the flight ID. You can also delete it in Flighty and leave
your MCP settings unchanged.

Change only the settings you need in the server environment, restart the MCP
server and refresh your client's tools. See [permission examples](docs/usage.md#writes)
and the client guides above for Docker setup. Hosted permissions apply to all
callers and are controlled by the server owner.

**Upgrading from v0.3.0 or earlier?** Review existing settings. Restricted actions
now need explicit permission. Flighty app telemetry is off by default. An existing
`FLIGHTY_ALLOW_TELEMETRY=true` still opts in. The MCP collects no telemetry of its own.

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLIGHTY_TOKEN` / `FLIGHTY_TOKEN_FILE` | none | Account credential for stdio; choose one |
| `FLIGHTY_TOOL_GROUPS` | `all` | Comma-separated [tool groups](docs/usage.md#tool-groups) to expose to MCP clients |
| `FLIGHTY_ALLOW_WRITES` | `true` | Required for all changes. Set to `false` for read-only access |
| `FLIGHTY_ALLOW_DESTRUCTIVE_WRITES` | `false` | Delete flights or plans, remove data and perform destructive imports |
| `FLIGHTY_ALLOW_SOCIAL_WRITES` | `false` | Manage friendships, sharing permissions, invitations and links |
| `FLIGHTY_ALLOW_ACCOUNT_WRITES` | `false` | Change profile, devices, integrations and global settings, request imports or exports |
| `FLIGHTY_ALLOW_ACCOUNT_DELETION` | `false` | Separate account-deletion permission with exact account ID confirmation |
| `FLIGHTY_ALLOW_TELEMETRY` | `false` | Allow explicitly requested [Flighty app telemetry](docs/usage.md#telemetry) |
| `FLIGHTY_CACHE_TTL` | `120` | Account cache lifetime in seconds |
| `FLIGHTY_TIMEOUT` | `60` | Upstream request timeout in seconds |
| `FLIGHTY_MAX_PAGES` | `100` | Maximum pages per account sync |
| `FLIGHTY_TRANSPORT` | `stdio` | `stdio` or `streamable-http` |
| `FLIGHTY_HOST` / `FLIGHTY_PORT` | `127.0.0.1` / `8000` | HTTP bind address/port; Docker binds `0.0.0.0` |
| `FLIGHTY_PATH` | `/mcp` | HTTP endpoint |

See [advanced usage](docs/usage.md#configuration) for locale, device/version headers
and transport flags. Keep credentials out of Git and Docker build arguments.

## 📡 API and tools

| Tools | What they do |
| --- | --- |
| `list_flights`, `sync_account`, `get_account_records` | Read flights, tickets, notes and account settings |
| `list_friends`, `list_friend_flights` | See your Flighty Friends, your preferences and the flights they share with you |
| `change_friend_setting` | Change your Live Activity preference or reset your push alerts for one friend |
| `search_flights`, `get_flight`, `poll_flight` | Search schedules and check flight details |
| `search_airports`, `search_airlines`, `search_aircraft_types`, `search_metro_areas` | Resolve names and codes |
| `get_schema`, `get_endpoint_catalog` | Explore supported routes and protobuf fields |
| `subscribe_flight`, `delete_flight`, `set_flight_archived`, `set_flight_mine` | Track, remove and organize flights |
| `update_ticket`, `set_flight_note`, `upsert_manual_flight` | Edit bookings, notes and manual flights |
| `get_when_to_leave_holidays`, `estimate_when_to_leave` | Preview departure holidays and travel estimates |
| `list_when_to_leave_plans`, `save_when_to_leave_plan`, `change_when_to_leave_plan` | Read and manage saved departure plans |
| `remove_profile_avatar`, `record_passport_shared` | Remove a photo or explicitly record a Passport share |
| `apply_changes` | Advanced access to all 50 sync actions, including [friend preferences](docs/usage.md#changing-a-friend-preference) and optional [diagnostic reports](docs/usage.md#telemetry) |
| `wait_for_sync` | Wait for an update notification |

Additional tools cover airport boards, radar, imports/exports, sharing and friend invites.
Browse the [full endpoint list](docs/endpoints.md), [sync actions](docs/sync-actions.md),
[API contracts](docs/api.md) and how the tools map to [app features](docs/feature-parity.md).

The 4.12 planner reads, driving preview and manual-plan lifecycle passed scoped
live checks. Access on other accounts and entitlement requirements remain unverified. Plan deletion and avatar removal require explicit
destructive confirmation. See the [4.12 contract details](docs/api.md#flighty-412-departure-plans-and-passport-additions).

Resources: `flighty://flights/{when}`, `flighty://account/{kind}` and
`flighty://schema/{name}`. Account resources return up to 200 records; tools support pagination.

## ⚠️ Upstream concerns

- **Unofficial API:** New Flighty versions may require verifying protobuf
  definitions, routes, headers and the token-export shortcut.
- **Writes are experimental:** Live validation is limited. Supervise changes and
  verify saved values. Account deletion has a separate switch.
- **Updates may replace fields:** Omitted fields can clear existing values in generic
  sync actions. `update_ticket` merges current data before changing supplied fields.
- **Ticket timestamps:** Flighty may reset `created` when a ticket is edited.
  `update_ticket` preserves other editable ticket values, not server-owned timestamps.
- **Request pacing:** Repeated account refreshes reuse a complete snapshot for
  60 seconds. Server quotas are undocumented; writes are never retried automatically.
- **Token lifetime is unknown.** A missing expiry claim does not guarantee
  permanent access. See [token security](#token-security).

## 🛠️ Local development

Only needed if you want to change the code or build your own image.

```bash
git clone https://github.com/swiftyspiffy/flighty-mcp.git
cd flighty-mcp
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

Run locally with `uv run flighty-mcp`. To build a development image:

```bash
docker build -t flighty-mcp:dev .
```

Tests use synthetic fixtures and block unmocked upstream traffic. See
[testing notes](docs/testing.md) for the optional, read-only live smoke test.

CI publishes `ghcr.io/swiftyspiffy/flighty-mcp:latest` after checks pass on `main`.
Images support `linux/amd64` and `linux/arm64`. Each build also has a `sha-<commit>`
tag. Version tags publish the matching Docker image and Python distributions
to GHCR and PyPI after checks pass. Once both are available, CI publishes
the version to the official MCP Registry. No Flighty credentials are needed
to build or publish. See [release notes for maintainers](docs/releases.md).

## 📝 License

[MIT](LICENSE) · Copyright (c) 2026 Cole Jelinek.

Inspired by [obeone/parcelapp-mcp](https://github.com/obeone/parcelapp-mcp).
