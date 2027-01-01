---
name: mpr-integration
description: Use when Codex needs to evaluate, repair, or scaffold integrations for Marco Polo Research Lab tools from explicit contracts, app profiles, seeded tasks, fixtures, verification scripts, or reusable login verification scaffolds. Trigger for black-box integration testing, seeded misconfiguration repair, contract drift checks, or reusable integration workflows for tools such as TAuth, `mpr-ui`, LLM Proxy, Ledger, or Pingwin.
license: Apache-2.0
deployment:
  include:
  - all
compatibility: "The harness requires uv, Python 3.11 or later, Bash, Git, and a configured Codex or Gemini runner. Browser tests have separate Node and Chrome requirements."
---

# MPR Integration

## Prerequisites

- Use `uv` and Python 3.11 or later for the Python harness. It invokes Bash and Git.
- Configure the selected Codex or Gemini runner and its authentication before a task run.
- Supply the task, contract, profile, fixture, and any declared seed patch.
- The TAuth verifier declares PyYAML 6.0.3.
- For browser tests, use npm, Node 22.12 or later, and Puppeteer 25.10.0.
- Supply a supported Chrome installation and its native dependencies.
- Browser tests retrieve verified shared assets from `raw.githubusercontent.com`. Package and browser installation also need network access when not cached.
- Live integration credentials and service access depend on the selected contract. The local fixture uses simulated authentication.

Run shared integration tasks from a stable contract:

1. choose a contract
2. choose an app profile
3. choose a seeded or greenfield task
4. run the bundled wrapper
5. run verification
6. classify the result as guide defect, agent defect, or environment defect

## Binding Authentication Ownership

For the normal MPR application contract, `mpr-ui` and TAuth are the sole
browser authentication authority. The implementing app's only authentication
input is `/config-ui.yaml`. Declarative `<mpr-*>` markup and listeners for the
documented `mpr-ui:auth:*` lifecycle let the app compose the shell and react
after authentication; they do not give it authority to authenticate, restore,
refresh, log out, inspect session material, or infer authentication from its own
API responses.

The app must not request protected workspace data until `mpr-ui` reports
`authenticated`. Its backend may validate the TAuth session to authorize
app-owned resources, but that is resource authorization, not a second browser
authentication flow.

For hosted production, TAuth manages tenant configuration. The documents
of the repository's deployment tool specify how to deploy TAuth.
See the [hosted TAuth procedure](references/contracts/tauth.md#decision-procedure).

## Binding LLM Proxy Client And Configuration

Read [the LLM Proxy integration contract](references/contracts/llm-proxy.md).
Use the official SDK for the host runtime. Validate and inject the client when
the integration starts. Use the host's existing configuration and secret
sources for connection settings and routing policy.

Go, Python, and Node.js keep the tenant bearer key on the backend. Swift and
Kotlin use an application access token and an authenticated application
backend. Treat the proxy's request work budget and the caller's deadline as
independent settings. Verify the installed client through a local HTTP server.

## Binding MPRLab Library Resolution

Use each MPRLab library's documented distribution inputs. For LLM Proxy, use
its [package selection contract](references/contracts/llm-proxy.md#package-selection).
For other MPRLab libraries, use the literal `@latest` tag on loaders,
stylesheets, scripts, bundle markers, and package specs.

Keep coupled references governed by the `@latest` contract on that tag.
Treat resolved versions as package manager metadata.

## Skill Path

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
export MPR_INTEGRATION_SKILL="$CODEX_HOME/skills/mpr-integration"
export MPR_INTEGRATION_RUNNER="$MPR_INTEGRATION_SKILL/scripts/run-agent"
```

## Quick Start

Set one runner command per agent:

```bash
export MPR_INTEGRATION_CODEX_RUNNER='codex exec --cwd "$MPR_INTEGRATION_AGENT_WORKDIR" "$(cat "$MPR_INTEGRATION_AGENT_PROMPT_FILE")"'
export MPR_INTEGRATION_GEMINI_RUNNER='gemini --cwd "$MPR_INTEGRATION_AGENT_WORKDIR" --prompt-file "$MPR_INTEGRATION_AGENT_PROMPT_FILE"'
```

Run the bundled example task:

```bash
tmp_root="$(mktemp -d)"
out_dir="$(mktemp -d)"

"$MPR_INTEGRATION_RUNNER" \
  codex \
  "$tmp_root/workdir" \
  "$MPR_INTEGRATION_SKILL/assets/tasks/tauth/wrong-browser-host.toml" \
  "$out_dir"
```

The output directory will contain:

- `prompt.txt`
- `metadata.json`
- `agent.stdout.log`
- `agent.stderr.log`
- `verify.stdout.log`
- `verify.stderr.log`

## Autonomy

Execute the full workflow without pausing for user confirmation between steps.
The validation gates defined in this workflow are the only stopping points.
Do not ask "should I proceed?" or "should I continue?" at intermediate steps.
Report the final outcome when the workflow completes or a gate stops it.

## Workflow

### 1. Choose the contract

Open only the contract you need:

- `references/contracts/tauth.md`
- `references/contracts/mpr-ui.md`
- `references/contracts/llm-proxy.md`
- `references/contracts/ledger.md`
- `references/contracts/pingwin.md`

Read `references/quality.md` when you need the grading rubric or failure classification.
For `mpr-ui`, treat `references/contracts/mpr-ui.md` as the default declarative contract:

- `/config-ui.yaml` is the browser-facing config surface
- `mpr-ui-config.js` plus `data-config-url` orchestrate auth attributes and bundle loading
- when the app needs a shared post-login loading surface, use `<mpr-header auth-transition>` and fire its optional `completionEvent` only after the authenticated app surface is ready
- if the app can restore an authenticated session during startup, wait for `MPRUI.whenAutoOrchestrationReady()` before dispatching the transition completion event
- if the task needs a visible login verifier on a scaffold or fixture page, use shipped `<mpr-auth-diagnostics>` instead of a bespoke status helper
- when a page has multiple auth surfaces, set `auth-target` explicitly on `<mpr-auth-diagnostics>` and on any `MPRUI.resolveAuthProfileSnapshot(...)` call so the verifier binds to the intended surface
- if the task needs an initial mirrored auth/profile read before later auth events fire, use `MPRUI.resolveAuthProfileSnapshot(target)` instead of probing `mpr-ui` internals
- if the task needs compact multi-provider choice UI only, use `<mpr-auth-provider-chooser providers='[...]'>` with explicit ordered providers; use `variant="icon-row"` only when the surrounding surface already explains the provider choices; verify `mpr-auth-provider:*` events as UI events only
- do not treat `<mpr-auth-provider-chooser>` as proof that Apple redirect login, Google GIS login, or email/password login is wired; authentication is complete only after the owning auth surface emits the normal `mpr-ui:auth:*` lifecycle
- direct `tauth.js` loading, manual `tauth-*` wiring, and application-owned authentication logic are forbidden
- exact browser hostnames belong in the chosen app profile; never infer them from the app name or repo layout
- if the task includes protected app routes, session-cookie validation, backend `401` behavior, or any claim that auth is "complete", also open `references/contracts/tauth.md`; `mpr-ui.md` covers browser shell/bootstrap, not backend auth middleware
- if the task includes TAuth email/password login, seeded password users, `password_auth`, or `/auth/password/login`, open `references/contracts/tauth.md`; require the shared `mpr-ui`/TAuth surface to own the completed flow and stop rather than adding a public app-owned password form or credential exchange
- if the task includes Apple Sign In redirects, Apple-only tenants, `/auth/apple/start`, or `return_to`, open both `references/contracts/mpr-ui.md` and `references/contracts/tauth.md`; use the provider chooser only as the visible choice primitive unless the current `mpr-ui@latest` contract explicitly documents provider-aware Apple redirect wiring

For `llm-proxy`, select the host, package source, configuration, and HTTP
checks from [the integration contract](references/contracts/llm-proxy.md).
Use its two-boundary verification when a native mobile SDK is in scope.

For `pingwin`, read `references/contracts/pingwin.md` before implementation:

- use the released official client and bind its API key to one approved tenant
- retain exact message intents and every returned notification identifier
- let Pingwin own provider retries and read status with the retained identifier
- record uncertain sends when a response is lost and reconcile before another send
- verify the private network or tunnel required by the client's plaintext gRPC transport

### 2. Choose the profile

Local and production are different environment classes. Localhost is a simplified development topology; it is useful for fast feedback but it is not representative production infrastructure. A localhost profile proves only the local wiring it names. Never infer production routing, auth, cookies, CORS, TLS, DNS, OAuth callbacks, reverse-proxy behavior, or static hosting from localhost tests.

Profiles bind the generic contract to exact app literals:

- cookie name
- refresh cookie name
- issuer
- public origin
- backend alias or extra browser hostnames when the app uses them
- browser auth API URL
- tenant id
- password login path when email/password auth is in scope
- ports
- route names

For every production or hosted profile, require the profile or adjacent deployment docs to identify:

- frontend origin
- backend/API origin
- whether the frontend and backend are same-origin or split-origin
- OAuth callback URL
- cookie domain, `Secure`, and `SameSite` behavior
- whether browser requests require CORS and cross-origin credentials
- DNS owner for each public hostname
- reverse-proxy owner and upstream target
- container or service port used by the proxy

If any required production value is missing, stop and classify the issue as a profile or contract gap instead of guessing from local development behavior.

Example local fixture profile:

- `assets/profiles/example.toml`

Hosted profile literals belong in the selected profile or the target app's deployment docs, not in this generic skill. If a task requires a production hostname, backend alias, OAuth callback URL, cookie name, tenant id, or public auth API URL and the selected profile does not provide it, stop and report the missing profile field.

Cookie names are profile literals, not shared defaults. They must be specific to the application and the environment so parallel apps and tiers do not collide. For example, a production profile may use `example_session` and `example_refresh`, while a development profile may use `example_development_session` and `example_development_refresh`.

For split-origin production apps, verify both origins as first-class surfaces. A working static frontend does not prove backend/API reachability, and a working backend direct probe does not prove browser auth, CORS, cookie, or OAuth redirect behavior.

### 3. Choose the task

Task files are declarative. They should say:

- which contract to use
- which profile to use
- which fixture to copy
- which seed to apply
- which verify script to run
- which prompt to send

Example task:

- `assets/tasks/tauth/wrong-browser-host.toml`

### 4. Run the wrapper

Use the stable shell contract:

```bash
"$MPR_INTEGRATION_RUNNER" <agent-name> <workdir> <task-file> <output-dir>
```

Do not embed wrapper logic into the task file. Keep the task declarative.

### 5. Interpret the result

If verification fails:

- use `references/quality.md` to classify the failure
- inspect the `metadata.json` and logs in the output directory
- report whether the failure is a guide defect, agent defect, or environment defect

## Bundled Resources

Open only what you need:

- Harness workflow and grading:
  - `references/quality.md`
  - `references/guide-template.md`
- Contracts:
  - `references/contracts/*.md`
- Example profile:
  - `assets/profiles/example.toml`
- Example task and seed:
  - `assets/tasks/tauth/wrong-browser-host.toml`
  - `assets/seeds/tauth/wrong-browser-host.patch`
- Example fixture:
  - `assets/fixtures/tauth-site/`
- Executable scripts:
  - `scripts/run-agent`
  - `scripts/verify/tauth.py`

## Guardrails

- Keep task files declarative.
- Keep contracts generic and profiles app-specific.
- Put raw CLI syntax in runner env vars, not in tasks.
- Keep verification scripts self-contained direct executables with `uv run --script` shebangs and inline metadata.
- Verify observable outcomes only.
- Apply the package selection rules above to each MPRLab library.
- Keep LLM Proxy tenant credentials and routing policy on the backend. Use the
  official SDK and prove the authenticated HTTP boundary with the installed
  package.
- Do not invent browser hostnames; read them from the selected profile.
- Do not assume production behaves like localhost. Treat same-origin local stacks and split-origin hosted stacks as separate systems with separate verification.
- Do not default cookie names to shared values such as `app_session` or `app_refresh`; read the exact app- and environment-specific cookie names from the selected profile.
- Stop when a required value is missing from the contract or profile instead of guessing.
- Use the smallest fixture that still proves the contract.
- When the contract is `mpr-ui`, prefer the single-path declarative shell integration:
  `/config-ui.yaml`, `mpr-ui-config.js`, `mpr-header[data-config-url]`, and a bundle marker with `data-mpr-ui-bundle-src`.
- When the contract is `mpr-ui`, reject application-owned login, session restore, refresh, logout, auth-cookie/storage/token access, auth-state polling, protected-API startup probes, and API-response-based authentication inference.
- When the contract is `mpr-ui` and the task needs visible login proof, prefer `<mpr-auth-diagnostics>` plus its `data-mpr-auth-diagnostics-*` attributes over custom status scripts or internal DOM probing.
- When the contract is `mpr-ui` and the task needs multi-provider choice UI, keep `<mpr-auth-provider-chooser>` compact and explicit, prefer `variant="icon-row"` for square icon-only horizontal controls, then verify auth completion separately through `mpr-ui:auth:*` or the TAuth contract.
