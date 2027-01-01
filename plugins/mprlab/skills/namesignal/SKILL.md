---
name: namesignal
description: Generate business names and check a name's availability with NameSignal. Use for business or brand naming, a check of one existing name, saved search results, and NameSignal account settings or prices through the NameSignal MCP server.
license: Apache-2.0
deployment:
  include:
  - all
compatibility: "Requires a configured NameSignal MCP server, a signed-in NameSignal account, and network access to the NameSignal API."
---

# NameSignal

[NameSignal](https://namesignal.mprlab.com) generates business names from a description and screens each name against its selected sources.
The MCP server supplies the same operations as the website and uses the same account.

## Prerequisites

- Use a configured NameSignal MCP server. This skill contains no server executable.
- Sign in to NameSignal. The server needs `TAUTH_SESSION_COOKIE_NAME` and `NAMESIGNAL_SESSION_COOKIE` in its private process environment.
- Use `https://namesignal-api.mprlab.com` as the API origin for the hosted service.
- Never request, show, or record the session value. The user supplies it to the server process.

If the connection is absent, tell the user and direct them to the website. Do not claim a NameSignal result without the service.

## Choose the operation

| User request | MCP tool |
| --- | --- |
| Generate names for a business | `searches_create` |
| Check one name that the user already has | `names_check` |
| Read progress or results | `searches_get`, `searches_list` |
| Add names to a completed search | `searches_add` |
| Remove a completed search | `searches_delete` |
| Read credits or prices | `balance_get`, `pricing_get` |
| Read or change account defaults | `settings_get`, `settings_update` |

Start with `tools/list`. The returned schemas are the argument contract.
Read [the search flow](references/flow.md) before an operation that uses credits.

## Rules

- A search, a name check, and an added batch can use credits. Show the quoted price and get confirmation first.
- Get confirmation from the user before `searches_delete` or `settings_update`.
- Report the decisions and evidence that NameSignal returns. Keep unavailable evidence explicit.
- Describe each result as a preliminary screen. It is not a trademark clearance or legal advice.
