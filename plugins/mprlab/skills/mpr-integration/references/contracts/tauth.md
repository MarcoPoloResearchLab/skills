# TAuth Integration

TAuth and `mpr-ui` are the sole browser authentication authority. TAuth owns Google sign-in, tenant-managed password and account policy, Apple redirect login when enabled, credential exchange, session issuance, refresh, logout, and authentication cookies; `mpr-ui` owns the browser interaction, shared forms, and lifecycle. The implementing app supplies `/config-ui.yaml` as its only authentication input. Its backend may validate the TAuth session to enforce resource authorization on protected routes, but that is not a second authentication flow and must never drive an app-owned browser auth state machine.

## Purpose

- `TAuth` owns Google login, email/password policy and endpoints, account policy and endpoints, optional Apple redirect login, logout, nonce, and session-cookie issuance.
- `mpr-ui` owns the browser login and account interaction, session restoration, shared forms, and documented auth lifecycle.
- The app owns `/config-ui.yaml` as its only browser authentication input and owns resource authorization for its protected routes.
- The app backend validates the exact TAuth-issued session with the published validator; it does not mint, refresh, reinterpret, or replace that session.
- The app does not own public login forms or direct credential exchange. If the selected shared `mpr-ui`/TAuth surface does not support a required provider flow, stop and extend the shared contract.
- If the app uses `<mpr-auth-provider-chooser>`, treat it as a provider-choice UI primitive only; it does not prove TAuth login, session issuance, or account state.

## Inputs

- Exact literals:
  - cookie names: exact app- and environment-specific literals from the selected profile, for example `example_session` in production and `example_development_session` in development
  - JWT issuer: `tauth`
  - browser-facing config endpoint: `/config-ui.yaml`
  - Google auth paths: `/auth/google`, `/auth/logout`, `/auth/nonce`
  - email/password auth paths: `/auth/password/login`, `/auth/password/signup`, `/auth/password/verify-email`, `/auth/password/reset/start`, `/auth/password/reset/complete`
  - account paths: `/auth/account/password/change`, `/auth/account/password/link/start`, `/auth/account/password/link/verify`, `/auth/account/google/link`, `/auth/account/unlink`, `/auth/account/disable`
  - Apple redirect start path when Apple auth is in scope: `/auth/apple/start`
  - Apple return target policy when Apple auth is in scope: explicit same-origin path, `current-origin`, or `current-url` as allowed by the selected app contract
  - same-origin local proxy paths: `/auth`, including the configured login, logout, nonce, Apple start, and session routes
  - forbidden browser shortcut: direct `tauth.js` script loading
- Files to touch:
  - `.env.example`
  - `docker-compose.yml`
  - `configs/tauth-config.yaml`
  - `configs/config.yaml`
  - `configs/config.localhost.yaml`
  - `cmd/server/main.go`
  - `internal/api/routes.go`
  - `internal/web/templates/layout.html`
  - `test/web/e2e/global-setup.ts`
  - `test/web/e2e/app.spec.ts`

| Input | Consumed by | Type | Required locally | Required when hosted | Notes |
| --- | --- | --- | --- | --- | --- |
| `PUBLIC_ORIGIN` | app + TAuth | browser-facing | yes | yes | Canonical browser origin for the app. |
| `PUBLIC_HOST` | supporting services | browser-facing | yes | yes | Host-only value for allowlists and callbacks. |
| `TAUTH_URL` | app + browser | browser-facing | yes | yes | Must be reachable by the browser and should come directly from the selected app profile. |
| `TAUTH_TENANT_ID` | app + `mpr-ui` config | browser-facing | yes | yes | Must match the tenant id in TAuth config. |
| `TAUTH_JWT_SIGNING_KEY` | app + TAuth | internal secret | yes | yes | Used by TAuth to sign and by the app to validate. |
| `GOOGLE_CLIENT_ID` | app + TAuth + `mpr-ui` | browser-facing | when Google is enabled | when Google is enabled | Shared Google OAuth client id. Apple-only tenants do not require it. |
| `TAUTH_APPLE_START_PATH` | TAuth + `mpr-ui` config | browser-facing | when Apple is enabled | when Apple is enabled | Explicit browser-facing redirect start path. |
| Apple service ID, team ID, key ID, private key, callback, notification endpoint | TAuth + deployment | server-side | when Apple is enabled | when Apple is enabled | Never copied into `/config-ui.yaml` or browser-visible surfaces. |
| Password endpoint paths | `mpr-ui` + TAuth | browser-facing | when password auth is enabled | when password auth is enabled | Login, signup, verify-email, reset-start, and reset-complete paths are explicit in `/config-ui.yaml` and must be exposed through the browser-facing auth origin. |
| Account endpoint paths | `mpr-ui` + TAuth | browser-facing | when account forms are mounted | when account forms are mounted | Password change/link, Google link, unlink, and disable paths are explicit in `/config-ui.yaml` and must be exposed through the browser-facing auth origin. |
| `TAUTH_PASSWORD_AUTH_ENABLED` | TAuth config | tenant policy | when password auth is in scope | when password auth is in scope | Maps to `password_auth.enabled: true` in the selected tenant. |
| `account_management.enabled` | TAuth config | tenant policy | when account forms are in scope | when account forms are in scope | Enables the configured account-management operations. |
| `TAUTH_PASSWORD_USER_EMAILS` | TAuth config + tests | seeded credential inventory | when password auth is in scope | when password auth is in scope | Non-secret list of normalized seeded login emails. Passwords and hashes must come from fixtures, secrets, or test-only seed material. |
| `TAUTH_COOKIE_DOMAIN` | TAuth | browser-facing | yes | yes | Must fit the deployed hostname. |
| `TAUTH_ALLOW_INSECURE_HTTP` | TAuth | browser-facing policy | yes | maybe | `true` for localhost HTTP, `false` for hosted HTTPS. |

## Source Of Truth

- `.env.example`
- `docker-compose.yml`
- `configs/tauth-config.yaml`
- `configs/config.yaml`
- `configs/config.localhost.yaml`
- `cmd/server/main.go`
- `internal/api/routes.go`
- `internal/web/templates/layout.html`
- `cmd/server/main_test.go`
- `test/web/e2e/global-setup.ts`
- `test/web/e2e/app.spec.ts`
- `cmd/mint-token/main.go`

## Decision Procedure

1. If local Docker is used, keep the browser on `http://localhost:8080` and proxy `TAuth` through the front door on the same origin.
2. For hosted deployment, read each browser-facing value from the selected app profile.
   - Manage tenant policy through TAuth.
   - Configure a TAuth deployment as the documents of the repository's deployment tool specify.
3. For local orchestration, add the tenant to `configs/tauth-config.yaml`.
4. In app config, require `TAUTH_URL`, `TAUTH_TENANT_ID`, `TAUTH_JWT_SIGNING_KEY`, issuer `tauth`, and the exact session cookie name from the selected profile. Require `GOOGLE_CLIENT_ID` only when Google is enabled.
5. In app startup, create one TAuth session validator solely for resource authorization, using signing key `TAUTH_JWT_SIGNING_KEY`, issuer `tauth`, and the exact app/environment-specific cookie name from the selected profile.
6. Mount resource-authorization middleware on protected app routes so requests without a valid TAuth session return `401`.
7. Serve `/config-ui.yaml` with `tauthUrl`, `tenantId`, `logoutPath`, `sessionPath`, and explicit Google, Apple, and password provider entries. Enabled Google carries `clientId`, `loginPath`, and `noncePath`. Enabled Apple carries `startPath`, `returnTo`, and an approved label. Enabled password auth carries every explicit `password` path. Mounted account forms carry every explicit `account` path.
8. Do not load `tauth.js` in the page template and do not create a second browser auth contract beside `/config-ui.yaml`.
9. Add backend resource-authorization tests using a minted profile-specific session when useful, and separate browser integration tests that complete the shared `mpr-ui`/TAuth lifecycle. A minted or injected browser cookie is not authentication-flow proof.
10. If email/password auth is in scope, set `password_auth.enabled: true` on the selected TAuth tenant. Seed normalized users with bcrypt `password_hash` values when the environment needs seeded login.
11. If signup or account actions are in scope, set `account_management.enabled: true`. Configure `password_signup`, test-only challenge return, link, unlink, and disable policy explicitly.
12. Keep every configured password and account endpoint on the same browser-facing auth origin as the rest of `/auth`; expose or proxy the exact configured paths alongside Google, logout, nonce, and session routes.
13. Do not build app-owned password or account forms or credential-exchange actions. `<mpr-password-auth>` and `<mpr-account-panel>` submit through the owning `mpr-ui` auth controller.
14. If the UI uses `<mpr-auth-provider-chooser>`, treat `mpr-auth-provider:email-submit` as UI intent only and require the shared `mpr-ui`/TAuth controller to own credential handling. The application must not read, store, submit, or redispatch the credentials.
15. Direct `tauth.js` loading and application calls such as `exchangePasswordCredential` are forbidden; they create a second browser authentication path.
16. If Apple redirect login is in scope, configure the selected tenant and browser-facing start path in TAuth, require the shared `mpr-ui` surface to start top-level navigation with the tenant id and validated return target, and prove completion only after the app returns and the shared session/profile path authenticates.
17. Keep Apple service IDs, team IDs, key IDs, private keys, client secrets, callback routing, and server-to-server notification endpoints in TAuth and deployment configuration. Keep authorization codes, ID tokens, state, and callback payloads out of browser config, DOM, storage, events, logs, diagnostics, and test helper output.
18. Keep password values, challenge tokens, Google credentials, nonce tokens, reset tokens, and link tokens inside the `mpr-ui` request boundary. Production UI assumes TAuth's configured delivery channel. Local fixtures may return challenge tokens only when `return_challenge_tokens` is explicitly enabled.

## Minimal Code Or Config Example

```yaml
auth:
  jwt_signing_key: "${TAUTH_JWT_SIGNING_KEY}"
  jwt_issuer: "tauth"
  cookie_name: "app_session"
  tauth_url: "${TAUTH_URL}"
  tauth_tenant_id: "${TAUTH_TENANT_ID}"
  google_client_id: "${GOOGLE_CLIENT_ID}"
  password_login_path: "/auth/password/login"
```

```yaml
tenants:
  - id: "example"
    tenant_origins:
      - "http://localhost:8080"
    google_web_client_id: "${GOOGLE_CLIENT_ID}"
    password_auth:
      enabled: true
      users:
        - email: "operator@example.com"
          display_name: "Operator"
          password_hash: "${TAUTH_OPERATOR_PASSWORD_HASH}"
    account_management:
      enabled: true
      password_signup:
        enabled: true
      return_challenge_tokens: false
    jwt_signing_key: "${TAUTH_JWT_SIGNING_KEY}"
    session_cookie_name: "app_session"
    refresh_cookie_name: "app_refresh"
```

The paired browser config uses the provider map:

```yaml
auth:
  tauthUrl: ""
  tenantId: "example"
  logoutPath: "/auth/logout"
  sessionPath: "/auth/session"
  providers:
    google:
      enabled: false
    apple:
      enabled: false
    password:
      enabled: true
  password:
    loginPath: "/auth/password/login"
    signupPath: "/auth/password/signup"
    verifyEmailPath: "/auth/password/verify-email"
    resetStartPath: "/auth/password/reset/start"
    resetCompletePath: "/auth/password/reset/complete"
  account:
    passwordChangePath: "/auth/account/password/change"
    passwordLinkStartPath: "/auth/account/password/link/start"
    passwordLinkVerifyPath: "/auth/account/password/link/verify"
    googleLinkPath: "/auth/account/google/link"
    unlinkPath: "/auth/account/unlink"
    disablePath: "/auth/account/disable"
```

```go
sessionValidator, err := sessionvalidator.New(sessionvalidator.Config{
    SigningKey: []byte(applicationConfig.Auth.JWTSigningKey),
    Issuer:     applicationConfig.Auth.JWTIssuer,
    CookieName: applicationConfig.Auth.CookieName,
})
```

## Expected Result

- Browser auth traffic stays on the app origin instead of pointing at a Docker-only hostname.
- `/config-ui.yaml` exposes browser-reachable auth config.
- The page does not depend on `tauth.js` as a separate integration layer.
- Unauthenticated protected API requests return `401`.
- A valid profile-specific session cookie unlocks protected routes; browser authentication tests separately prove that the shared `mpr-ui`/TAuth flow issues and consumes it.
- When email/password auth is in scope, the selected tenant has `password_auth.enabled: true`, seeded bcrypt credentials, and the shared `mpr-ui`/TAuth surface completes the flow without app-owned credential handling.
- When account management is in scope, the selected tenant enables `account_management` and `<mpr-account-panel>` applies successful updates or disablement to the shared controller state.
- Password auth does not create a second session model; downstream services still validate the profile-specific session cookie and issuer `tauth`.
- When Apple auth is in scope, the browser starts at the configured TAuth Apple start path, TAuth handles the callback, and the app proves login only through the returned session/profile state.
- Apple-only tenants require no Google client or Google browser paths.
- Apple Developer credentials, callback configuration, and notification endpoints remain server-side.
- Provider chooser UI events are never treated as TAuth login proof without a resulting TAuth-issued session cookie.

## Verification

```bash
# bring up the local stack
./scripts/up.sh

# verify the browser-facing config is exposed
curl -fsS http://localhost:8080/config-ui.yaml

# verify protected routes reject unauthenticated requests
curl -i http://localhost:8080/api/jobs

# verify password login when the task enables password auth
curl -i \
  -H 'Content-Type: application/json' \
  -X POST \
  --data '{"email":"operator@example.com","password":"test-password"}' \
  http://localhost:8080/auth/password/login

# mint an authenticated session cookie for local checks
TAUTH_JWT_SIGNING_KEY="$TAUTH_JWT_SIGNING_KEY" \
LEDGER_GRPC_ADDR=localhost:50051 \
go run ./cmd/mint-token > /tmp/example-session.txt

# verify the same route succeeds with a valid cookie
curl -sS \
  -H "Cookie: app_session=$(cat /tmp/example-session.txt)" \
  http://localhost:8080/api/jobs

# verify the UI config builder contract
go test ./cmd/server -run TestBuildUIConfig_UsesConfiguredPublicOrigin -count=1

# verify browser auth and protected-route behavior
cd test/web && \
EXAMPLE_BASE_URL=http://localhost:8080 \
TAUTH_JWT_SIGNING_KEY="$TAUTH_JWT_SIGNING_KEY" \
LEDGER_GRPC_ADDR=localhost:50051 \
npx playwright test app.spec.ts
```

## Failure Map

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Browser login points at `http://tauth:8443` | `TAUTH_URL` was set to a container-internal hostname | Set `TAUTH_URL` to the browser-facing auth API URL from the selected profile and keep same-origin proxying in place when the profile expects it. |
| Template still loads `tauth.js` | app introduced a second browser integration path outside `/config-ui.yaml` | Remove the direct script dependency and keep `mpr-ui` pointed at the same-origin auth endpoints through `/config-ui.yaml`. |
| Valid-looking cookie still gets `401 session required` | signing key, issuer, or cookie name does not match TAuth | Align `TAUTH_JWT_SIGNING_KEY`, issuer `tauth`, and the exact profile-specific cookie name on both sides. |
| Localhost works but hosted cookies fail | cookie domain or insecure-HTTP setting still assumes localhost | Set `TAUTH_COOKIE_DOMAIN` and `TAUTH_ALLOW_INSECURE_HTTP` for the real hostname and TLS mode. |
| `mpr-ui` shows auth controls but nothing happens | `/config-ui.yaml` is missing or the enabled provider paths are wrong | Serve the provider map and keep the enabled provider paths exact. |
| Password login returns `password_auth_not_configured` | selected tenant does not enable password auth | Set `password_auth.enabled: true` and seed users in the TAuth tenant config used by the app. |
| Password login returns `invalid_credentials` for the seeded user | email normalization, password fixture, or bcrypt hash is wrong | Use the normalized email from the profile/task seed and regenerate the bcrypt hash from the exact test password. |
| Password login succeeds but protected app route stays `401` | app validates a different cookie name, issuer, or signing key than TAuth issued | Keep password and Google login on the same TAuth session finalizer and align validator literals from the selected profile. |
| Provider chooser email submit fires but password login never happens | the integration used the chooser event as credential submission | Mount `<mpr-password-auth mode="login">` against the owning auth surface. |
| App shows authenticated UI after provider selection | provider-choice events were treated as auth completion | Wait for a TAuth-issued session cookie and `mpr-ui:auth:authenticated` or an equivalent profile/session proof. |
| Apple login redirects to an unsafe or unexpected URL | return target was inferred or accepted from arbitrary input | Use only the explicit return target policy in the selected app profile/contract and validate before navigation. |
| Apple provider secrets appear in browser config or diagnostics | server-side Apple deployment settings leaked into the browser contract | Remove service IDs, team IDs, keys, secrets, codes, ID tokens, and callback payloads from browser-visible surfaces. |
| Signup, reset, or account actions fail before a request | `/config-ui.yaml` is missing required explicit paths or TAuth tenant policy is disabled | Add the complete password/account path section and enable the matching TAuth policy. |

## Stop Rules

- Stop if you do not know the real browser-facing origin for the deployment.
- Stop if the cookie domain or TLS mode is unknown for hosted deployment.
- Stop if the front door cannot proxy same-origin browser auth traffic.
- Stop if the app wants to load `tauth.js` directly instead of using `/config-ui.yaml` plus the documented browser-facing auth routes.
- Stop if the app wants to call login, refresh, logout, or session endpoints itself; inspect auth cookies/storage/tokens/claims; or infer browser authentication from a protected API response.
- Stop if password auth is in scope but the selected profile or task does not identify the tenant policy and every browser-facing password path.
- Stop if account management is in scope but the selected profile or task does not identify account policy and every browser-facing account path.
- Stop if Apple auth is in scope but the selected profile or task does not identify the browser-facing Apple start path, tenant id, and return target policy.
- Stop if an integration treats `<mpr-auth-provider-chooser>` events as proof of TAuth login without a resulting session.

## Change Checklist

- [ ] `TAUTH_URL` is browser-facing, not container-internal.
- [ ] Local Docker keeps browser auth on the same origin.
- [ ] The app validates the exact profile-specific session cookie with issuer `tauth`.
- [ ] `/config-ui.yaml` exposes the exact auth keys required by `mpr-ui`.
- [ ] `/config-ui.yaml` has explicit Google, Apple, and password provider entries and at least one enabled provider.
- [ ] The page does not load `tauth.js` as a separate browser dependency.
- [ ] The app has no login, refresh, logout, session, credential-exchange, cookie/storage/token, or independent auth-state implementation.
- [ ] Protected app routes return `401` without a valid cookie.
- [ ] Backend authorization tests validate a real profile-specific session, and browser auth tests complete the shared `mpr-ui`/TAuth flow without app-owned login or cookie injection.
- [ ] If password auth is in scope, the tenant config enables `password_auth` and seeds normalized bcrypt credentials.
- [ ] If password auth is in scope, `/auth/password/login` is browser-facing on the same auth origin and returns profile JSON plus the configured cookies.
- [ ] If password auth is in scope, every password endpoint path is explicit and browser-facing on the same auth origin.
- [ ] If account management is in scope, `account_management` is enabled and every account endpoint path is explicit and browser-facing.
- [ ] If password auth is in scope, password login tests prove the downstream protected route accepts the resulting session cookie.
- [ ] If Apple auth is in scope, the start path, tenant id, and return target policy are explicit and browser-facing.
- [ ] If Apple auth is in scope, Developer portal credentials, callback configuration, and notification endpoints remain in TAuth/deployment configuration.
- [ ] If Apple auth is in scope, tests prove returned session restoration and no browser-visible callback or secret material.
- [ ] If `<mpr-auth-provider-chooser>` is used, tests prove provider events do not leak credentials and do not replace session-cookie validation.

## Forward-Only Note

There is no direct `tauth.js`, app-owned password/account form, or application auth-state compatibility path. Authentication remains owned by the shared `mpr-ui`/TAuth combination; implementing apps supply `/config-ui.yaml`, mount the shared components, react after the documented lifecycle, and authorize their own resources with the published TAuth validator.


## Authenticated Application Streams

The application owns authorization for its streamed resources.
Bound each stream by the validated session expiry.
Reject a session without a future expiry before the stream starts.
Stop an expired stream and require a valid session for its next connection.
Do not send a database result after the stream context expires or is canceled.

Shared `mpr-ui` and TAuth retain session recovery ownership.
Application stream recovery must use the current shared authentication transport.
A renewed session authorizes a new resource request. It does not repeat completed domain work.

Use `MPRUI.authenticatedFetch` for protected application stream requests.
The application can parse resource events and reconnect after transport interruption.
Cancel the previous stream when a shared authentication lifecycle event replaces or closes the application session.
Do not infer authentication from stream closure or request status.
Do not call authentication endpoints from the application stream adapter.
