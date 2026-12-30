# Example conversations

These conversations use fictional trips. Your MCP client controls how
the answers look. With a connected account, prompts use your own Flighty
data and can change it when writes are enabled.

## Check your next flight

> When’s my next flight, and will it have Starlink?

**Example reply**

Your next flight leaves Seattle on Friday, January 15 at 8:15 AM Pacific
and arrives in Boston at 4:30 PM Eastern. Flighty predicts Starlink on
this route. It hasn’t confirmed service on your aircraft.

The assistant uses `list_flights` to find your next trip, then calls
`get_flight` with `include_connectivity=true` for that flight. If Flighty
provides neither a prediction nor an aircraft report, availability is **unknown**.

[More about Wi-Fi predictions](usage.md#check-in-flight-wi-fi)

## Find a Flighty Friend’s arrival

> Alex shared two flights arriving at Boston Logan on January 15. Which
> one is Alex taking, and when should I plan to pick them up?

**Example reply**

Alex is on the flight from Chicago, scheduled to arrive at 6:40 PM
Eastern. Allow extra time for Alex to reach the pickup area. They’re
tracking the earlier flight from Denver for someone else.

`list_friend_flights` includes `friend_is_traveling` to distinguish those
cases. Shared flights are read-only. If you selected specific
[tool groups](usage.md#tool-groups), include `friends` for this lookup.

## Ask to delete a flight in read-only mode

**Deletion request.** This example assumes `FLIGHTY_ALLOW_WRITES=false`.
To check permissions safely on any setup, use the follow-up prompt below.

> Delete my Seattle to Boston flight.

**Example reply**

I didn’t delete your flight. You can remove it in Flighty and keep this
server read-only. Deleting it here requires both write and destructive
write permissions.

**Follow-up**

> Check whether you can delete a flight. Explain which settings control
> deletion and what else they allow. Leave my settings and flights alone.

The assistant can check `get_endpoint_catalog` locally. The `delete_flight`
tool requires `FLIGHTY_ALLOW_WRITES=true` and
`FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true`. These settings also allow other
destructive operations, including bulk flight deletion. If you filter
tools, include `management` alongside your existing groups. After any
change, restart the server and refresh your client's tools. The deletion
tool still requires confirmation of the exact flight ID.

[Permission and restart instructions](usage.md#when-a-tool-is-missing)

## Record a seat change

**Writes to your Flighty account.** Use this prompt only when you want
to update a seat you already selected with the airline.

> In Flighty, record seat 14A for my Seattle to Boston flight on
> January 15. If more than one flight matches, ask me which one first.

**Example reply after a successful update**

I saved seat 14A in Flighty for the 8:15 AM flight from Seattle to Boston.
Your airline reservation is unchanged.

The assistant finds the flight with `list_flights` and updates the seat
with `update_ticket`, which preserves other known ticket fields. This
requires the `management` group and `FLIGHTY_ALLOW_WRITES=true`.

[Back to setup](../README.md#using-the-mcp) · [Tool groups and permissions](usage.md#tool-groups)
