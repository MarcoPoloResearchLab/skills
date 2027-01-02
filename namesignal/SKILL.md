---
name: namesignal
description: Generate business names and check a name's availability with NameSignal. Use for business or brand naming, a check of one existing name, saved search results, and NameSignal account settings or prices through the NameSignal MCP server.
license: Apache-2.0
deployment:
  include:
  - all
compatibility: "Requires an MCP client with Streamable HTTP and OAuth support, a NameSignal account, and network access to the NameSignal API."
---

# NameSignal

[NameSignal](https://namesignal.mprlab.com) generates business names from a description and screens each name against its selected sources.
The hosted MCP server supplies the same operations as the website and uses the same account.

## Prerequisites

Connect the MCP client to `https://namesignal-api.mprlab.com/mcp`. The connection needs no local server, API key, or session cookie.

1. Add the server. For Claude Code, the user can run this command:

   ```sh
   claude mcp add --transport http namesignal https://namesignal-api.mprlab.com/mcp
   ```

   For Codex, the user can run this command:

   ```sh
   codex mcp add namesignal --url https://namesignal-api.mprlab.com/mcp
   ```

   For a different client, add the URL as a Streamable HTTP server with OAuth.
2. The user signs in and gives consent in the browser. In Claude Code, `/mcp` starts the sign-in. In Codex, `codex mcp login namesignal` starts it.
3. Call `balance_get` to confirm the account.

The sign-in page offers Google, GitHub, and password sign-in. A user who has only Apple sign-in must first sign in to the website in the same browser.
The client stores and refreshes its tokens. Never request, show, or record a token or password.

If the connection is absent, tell the user and direct them to these steps or to the website. Do not claim a NameSignal result without the service.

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
