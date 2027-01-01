# `mpr-ui` Integration

`mpr-ui`, together with TAuth, is the sole browser authentication authority. It owns the declarative shell components, `/config-ui.yaml` bootstrap, automatic bundle orchestration, the optional shared auth transition screen, the shipped login diagnostics surface, and auth lifecycle events. The implementing app's only authentication input is its app-owned `/config-ui.yaml`. The app may mount declarative `<mpr-*>` shell markup and react to documented auth events after they fire, but it does not own or participate in login, session restoration, refresh, logout, cookie handling, or authentication decisions. A gateway may expose or proxy browser-facing TAuth routes; that routing does not make the app an authentication authority.

## Purpose

- `mpr-ui` owns the shared header, footer, user control, and bootstrap contract.
- Load every `mpr-ui` library asset through its literal `@latest` tag.
- The app owns `/config-ui.yaml`, which is its only authentication input.
- The app configures shell composition and appearance through the supported `<mpr-*>` DSL.
- The app reacts to event handling after auth state changes; it must not infer authentication independently.
- The app requests protected workspace data only after `mpr-ui` reports `authenticated` and clears app-owned workspace state after `unauthenticated`.
- An application API failure after `mpr-ui` reports authenticated is a workspace, authorization, or integration error; app code must not reinterpret it as a signed-out session.
- When the app opts into `auth-transition`, the app also owns the exact moment when the transition releases after the authenticated UI is ready.
- Normal integrations use one path: `/config-ui.yaml` plus `mpr-header[data-config-url]`.
- If a non-production page needs visible login verification, the app may add shipped `<mpr-auth-diagnostics>` without inventing a separate auth status contract.
- Google, Apple, and password providers are configured through the explicit `/config-ui.yaml` provider map and rendered by the owning header or login button.
- Shared password and account forms use `<mpr-password-auth>` and `<mpr-account-panel>` with the same owning auth controller as the header or login button.
- If a page needs compact provider-choice events without an owning auth controller, the app may add `<mpr-auth-provider-chooser>` with an explicit ordered provider list and optional `variant="icon-row"` horizontal square icon-only controls.
- `<mpr-auth-provider-chooser>` is a UI/event primitive only. It does not complete Apple, Google, or email/password authentication and does not replace `mpr-ui:auth:*` lifecycle proof.
- Exact frontend, backend-alias, and auth hostnames come from the chosen app profile, not from inference.
- Backend protected-route validation is not defined by this contract; when the task includes session-cookie validation or authenticated API `401` behavior, also apply `references/contracts/tauth.md`.

## Inputs

- Exact literals:
  - CSS: `https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.css`
  - Google Identity Services: `https://accounts.google.com/gsi/client`
  - YAML parser: `https://cdn.jsdelivr.net/npm/js-yaml@5.4.2/dist/browser/js-yaml.umd.min.js`
  - bootstrap script: `https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui-config.js`
  - bundle marker: `data-mpr-ui-bundle-src="https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.js"`
  - required header attribute: `data-config-url="/config-ui.yaml"`
  - supported shell styling surface: `<mpr-*>` attributes, slots, `horizontal-links`, `menu`, `theme-switcher`, `theme-config`, `auth-transition`
  - auth events: `mpr-ui:auth:authenticated`, `mpr-ui:auth:unauthenticated`
  - additional auth lifecycle events: `mpr-ui:auth:status-change`, `mpr-ui:auth:error`
  - optional bootstrap helper for startup races: `MPRUI.whenAutoOrchestrationReady()`
  - optional auth snapshot helper for startup assertions: `MPRUI.resolveAuthProfileSnapshot(target)`
  - optional verification surface for non-production pages: `<mpr-auth-diagnostics>`
  - required diagnostics binding: `auth-target` selector for the owning auth surface
  - stable diagnostics assertion surface: `data-mpr-auth-diagnostics-*`
  - redirect-provider test helpers: `MPRUI.testing.prepareRedirectProvider(target, "apple")`, `MPRUI.testing.navigateRedirectProvider(target, "apple")`
  - optional compact provider-choice primitive when the current `mpr-ui@latest` contract documents it: `<mpr-auth-provider-chooser providers='["apple","google","email"]'>`
  - optional provider chooser variant: `variant="icon-row"` for compact horizontal square icon-only buttons with preserved accessible names
  - provider chooser UI events: `mpr-auth-provider:select`, `mpr-auth-provider:email-submit`, `mpr-auth-provider:email-mode`, `mpr-auth-provider:error`
  - password form modes: `login`, `signup`, `verify-email`, `reset-start`, `reset-complete`
  - account panel actions: `password-change`, `password-link-start`, `password-link-verify`, `google-link`, `unlink`, `disable`
  - password form events: `mpr-ui:password-auth:submit`, `mpr-ui:password-auth:status`
  - account panel events: `mpr-ui:account-panel:submit`, `mpr-ui:account-panel:status`, `mpr-ui:account:updated`, `mpr-ui:account:challenge-issued`, `mpr-ui:account:disabled`
  - forbidden integration shortcuts for normal integrations: direct `tauth.js` script tag, manual `tauth-*` auth attributes, direct `initAuthClient` / `getCurrentUser` calls, integration CSS that targets `mpr-ui` internals
- Files to touch:
  - `internal/web/templates/layout.html`
  - `internal/web/static/app.js`
  - `cmd/server/main.go`
  - `internal/web/templates_test.go`
  - `test/web/e2e/app.spec.ts`

| Input | Consumed by | Type | Required locally | Required when hosted | Notes |
| --- | --- | --- | --- | --- | --- |
| `/config-ui.yaml` | browser + `mpr-ui` | browser-facing | yes | yes | Served by the app. |
| `tauthUrl` | `mpr-ui` | browser-facing | yes | yes | Empty string is valid for same-origin; any non-empty value must be reachable by the browser and should come directly from the selected app profile. |
| `tenantId` | `mpr-ui` | browser-facing | yes | yes | Must match the TAuth tenant. |
| `logoutPath` / `sessionPath` | `mpr-ui` | browser-facing | yes | yes | Shared route names are explicit, not inferred. |
| `providers.google` | `mpr-ui` | browser-facing | when enabled | when enabled | Requires `enabled`, `clientId`, `loginPath`, and `noncePath`. Disabled shape is only `{ enabled: false }`. |
| `providers.apple` | `mpr-ui` | browser-facing | when enabled | when enabled | Requires `enabled`, `startPath`, `returnTo`, and approved `label`. Disabled shape is only `{ enabled: false }`. |
| `providers.password` | `mpr-ui` | browser-facing | yes | yes | Requires explicit `enabled`. When enabled, `auth.password` is required. |
| `password` | `mpr-ui` | browser-facing | when password is enabled | when password is enabled | Requires explicit login, signup, email verification, reset-start, and reset-complete paths. |
| `account` | `mpr-ui` | browser-facing | when account forms are mounted | when account forms are mounted | Requires explicit password-change, password-link start/verify, Google-link, unlink, and disable paths. |

## Source Of Truth

- `internal/web/templates/layout.html`
- `internal/web/static/app.js`
- `cmd/server/main.go`
- `cmd/server/main_test.go`
- `internal/web/templates_test.go`
- `test/web/e2e/app.spec.ts`

## Decision Procedure

1. Serve `/config-ui.yaml` from the backend before integrating the shell, because it is the only browser-facing runtime config for `mpr-ui`.
2. Put `tauthUrl`, `tenantId`, `logoutPath`, `sessionPath`, and all three explicit provider entries in `/config-ui.yaml`. Add `password` when password auth is enabled. Add `account` when account forms are mounted. Source exact literals from the selected app profile and do not duplicate those values in template markup or app JS.
3. Load `mpr-ui.css`, `js-yaml`, and `mpr-ui-config.js` in the page template. Load Google Identity Services when Google is enabled.
4. Add a bundle marker with `data-mpr-ui-bundle-src` that points at the literal `@latest` `mpr-ui.js` URL.
5. Render `mpr-header` with `data-config-url="/config-ui.yaml"`.
6. Let `mpr-ui-config.js` auto-orchestrate config application and bundle loading from the marker; do not introduce a second boot path when `data-config-url` is available.
7. Render `mpr-user` and `mpr-footer` if the page uses the shared shell.
8. Express shell composition and appearance through supported `<mpr-*>` attributes, slots, and documented JSON DSL payloads. If the app has a visible loading gap after login or session recovery, use `auth-transition` on `<mpr-header>` instead of inventing a second overlay contract.
9. If `auth-transition.completionEvent` is set, dispatch that document-level event only after the authenticated app surface has finished its first render or hydration work.
10. If the app can restore an authenticated session during startup and may dispatch its ready event immediately, wait for `MPRUI.whenAutoOrchestrationReady()` before dispatching the transition completion event so the header listener is attached first.
11. If a non-production page needs visible login verification, render `<mpr-auth-diagnostics auth-target="...">` next to the auth surface instead of building a custom status widget.
12. Always set `auth-target` explicitly on `<mpr-auth-diagnostics>`.
13. If the task needs the current mirrored auth/profile state before later auth events fire, call `MPRUI.resolveAuthProfileSnapshot(target)` with the same explicit target instead of reading `mpr-ui` internals.
14. If the task needs compact multi-provider choice UI, render `<mpr-auth-provider-chooser>` with an explicit ordered `providers` JSON array. Supported provider IDs are `apple`, `google`, and `email`. Use `variant="icon-row"` when the page copy or layout already explains the provider choices and the visual control should stay to one row of square icon buttons.
15. Treat `mpr-auth-provider:*` events as UI intent only. Do not reveal authenticated UI, claim login success, or satisfy a provider-auth task until the owning auth path emits `mpr-ui:auth:authenticated` or the paired TAuth contract proves the session.
16. For Apple redirect login, configure `providers.apple`, open `references/contracts/tauth.md`, and verify the browser-facing start path, tenant, registered origin, session restore path, and deployment-owned Apple settings. The chooser alone is insufficient.
17. Mount `<mpr-password-auth>` with one explicit mode and `auth-target` when it is not nested in the owning auth surface. Let it own credential submission and wait for `mpr-ui:auth:*` lifecycle events before changing protected app state.
18. Mount `<mpr-account-panel>` with one explicit action and the same owning auth controller. It requires authenticated state and never performs an independent session probe.
19. Keep passwords, challenge tokens, Google credentials, nonce tokens, reset tokens, and link tokens out of app JS, attributes, events, storage, logs, diagnostics, and rendered output. Shared component events contain status and stable codes only.
20. Do not add integration-specific CSS that targets `mpr-ui` internals; if a requirement cannot be expressed through the DSL, stop and extend the contract first.
21. Do not load `tauth.js` and do not manually set `tauth-url`, `tauth-login-path`, `tauth-logout-path`, or `tauth-nonce-path` in normal integrations when `/config-ui.yaml` is available.
22. In app JS, listen for `mpr-ui:auth:authenticated` and `mpr-ui:auth:unauthenticated`; add `mpr-ui:auth:error`, `mpr-ui:auth:status-change`, or focused account events only when the task needs them.
23. Do not call TAuth auth endpoints, inspect auth cookies/storage/tokens/claims, maintain an application auth state machine, or probe a protected application API to decide whether the browser is authenticated.
24. Make the first protected application API request only after the documented `mpr-ui:auth:authenticated` lifecycle or a documented current-state surface from `mpr-ui@latest` reports authenticated. Register lifecycle listeners before app startup and reconcile already-settled state through that documented surface.
25. Treat all application API failures after that boundary as workspace, authorization, or integration failures. Never downgrade `mpr-ui` authentication or start a second auth flow from an application API status.
26. If the task includes protected app routes, session-cookie validation, authenticated API authorization behavior, password auth, or account actions, open `references/contracts/tauth.md` as a second required contract and follow its TAuth policy and resource-authorization steps.
27. If the current `mpr-ui@latest` surface lacks `mpr-ui-config.js`, the bundle marker contract, or a requested component, stop and extend the shared contract; do not pin an older release.

## Minimal Code Or Config Example

```yaml
environments:
  - description: "Local"
    origins:
      - "http://localhost:8080"
    auth:
      tauthUrl: ""
      tenantId: "example"
      logoutPath: "/auth/logout"
      sessionPath: "/auth/session"
      providers:
        google:
          enabled: true
          clientId: "YOUR_GOOGLE_CLIENT_ID"
          loginPath: "/auth/google"
          noncePath: "/auth/nonce"
        apple:
          enabled: true
          startPath: "/auth/apple/start"
          returnTo: "current-origin"
          label: "Sign in with Apple"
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

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.css">
<script src="https://accounts.google.com/gsi/client" async defer></script>
<script src="https://cdn.jsdelivr.net/npm/js-yaml@5.4.2/dist/browser/js-yaml.umd.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui-config.js"></script>
<script
  id="mpr-ui-bundle"
  type="application/json"
  data-mpr-ui-bundle-src="https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.js"
></script>

<mpr-header
  data-config-url="/config-ui.yaml"
  brand-label="Example App"
  brand-href="/"
  auth-transition='{"title":"Opening Example App","message":"Loading your authenticated workspace.","completionEvent":"example:app-ready"}'
  horizontal-links='{"alignment":"right","links":[{"label":"Docs","href":"/docs"}]}'
>
  <mpr-user slot="aux" display-mode="avatar" logout-url="/" logout-label="Sign out"></mpr-user>
</mpr-header>
<mpr-footer theme-switcher="square"></mpr-footer>
```

Optional verification scaffold for a non-production integration page:

```html
<mpr-header id="app-header" data-config-url="/config-ui.yaml"></mpr-header>
<mpr-auth-diagnostics auth-target="#app-header"></mpr-auth-diagnostics>
<mpr-password-auth
  mode="login"
  auth-target="#app-header"
></mpr-password-auth>
<mpr-account-panel
  action="password-change"
  auth-target="#app-header"
></mpr-account-panel>
```

Optional compact provider-choice primitive:

```html
<mpr-auth-provider-chooser
  id="login-provider-choice"
  providers='["apple","google","email"]'
  variant="icon-row"
></mpr-auth-provider-chooser>
```

```js
var APP_READY_EVENT = 'example:app-ready';

function dispatchAppReady() {
  document.dispatchEvent(new CustomEvent(APP_READY_EVENT));
}

function waitForAutoOrchestrationReady() {
  if (window.MPRUI && typeof window.MPRUI.whenAutoOrchestrationReady === 'function') {
    return window.MPRUI.whenAutoOrchestrationReady();
  }
  return Promise.resolve();
}

document.addEventListener('mpr-ui:auth:authenticated', function () {
  // fetch app data, show authenticated UI, then:
  dispatchAppReady();
});

document.addEventListener('mpr-ui:auth:unauthenticated', function () {
  // clear state, hide authenticated UI
});

// If startup can restore an already-authenticated session before your app JS finishes
// booting, dispatch APP_READY_EVENT only after auto-orchestration is ready.
waitForAutoOrchestrationReady().then(function () {
  // startup path that releases the transition after authenticated UI restore
});
```

```js
MPRUI.resolveAuthProfileSnapshot('#app-header').then(function (snapshot) {
  // use the mirrored auth/profile state for startup assertions
  void snapshot;
});
```

## Expected Result

- `mpr-header` and `mpr-footer` render on page load.
- `/config-ui.yaml` is the only browser-facing shell config and the loader applies it before the runtime bundle boots.
- The provider map can represent any explicit Google, Apple, and password combination without provider fallbacks.
- Apple starts through top-level TAuth navigation and returns through the ordinary session/profile lifecycle.
- Shell composition and appearance come from the documented DSL instead of ad hoc CSS overrides.
- The template does not load `tauth.js` or duplicate `tauth-*` auth attributes in the normal integration path.
- Auth-aware UI reacts only after the documented `mpr-ui:auth:*` events fire.
- The browser makes no protected app API request before `mpr-ui` reports authenticated, and an app API failure never becomes an application-owned auth decision.
- When `auth-transition.completionEvent` is used, the transition screen clears only after the app dispatches that event.
- If a diagnostics surface is rendered, it reaches `Authenticated` and mirrors the expected user profile without extra app-specific status glue.
- Browser-visible config, events, storage, diagnostics, and test helper output contain no Apple secrets, callback codes, tokens, or raw state.
- If a provider chooser is rendered, it stays compact, preserves explicit provider order, keeps icon-row buttons accessible when that variant is used, emits only `mpr-auth-provider:*` UI events, and does not expose raw credentials.
- Every MPRLab library URL uses its literal `@latest` tag; the page contains no MPRLab library version pin or lock.
- When protected-route semantics are in scope, this contract is paired with `tauth.md` so authenticated UI does not mask unauthenticated backend access.

## Verification

```bash
# bring up the local stack
./scripts/up.sh

# inspect the page shell contract directly
page_html="$(curl -fsS http://localhost:8080/)"
printf '%s' "$page_html" | \
  rg 'mpr-header|mpr-footer|mpr-ui-config.js|data-mpr-ui-bundle-src|/config-ui.yaml'

# verify the template does not introduce a second integration path
if printf '%s' "$page_html" | \
  rg 'tauth.js|tauth-login-path|tauth-logout-path|tauth-nonce-path'; then
  exit 1
fi

# inspect the browser config used by mpr-ui
curl -fsS http://localhost:8080/config-ui.yaml

# verify template-level mpr-ui literals
go test ./internal/web -run 'TestTemplateRendering_(MprUiCDNReferences|MprUiComponents|NoInvalidMprUiAttributes)' -count=1

# verify shell rendering and auth-aware UI behavior
cd test/web && \
EXAMPLE_BASE_URL=http://localhost:8080 \
TAUTH_JWT_SIGNING_KEY="$TAUTH_JWT_SIGNING_KEY" \
LEDGER_GRPC_ADDR=localhost:50051 \
npx playwright test app.spec.ts
```

If the page includes `<mpr-auth-diagnostics>`, confirm `data-mpr-auth-diagnostics-status="authenticated"`, confirm the last event reflects the expected auth lifecycle, and confirm the mirrored profile snapshot matches the signed-in user. When a startup assertion must run before later auth events fire, compare against `MPRUI.resolveAuthProfileSnapshot(target)` instead of reading `mpr-ui` internals.

If Apple is enabled, use `MPRUI.testing.prepareRedirectProvider(target, "apple")` to assert the configured TAuth origin, start path, tenant, and same-origin return target without navigation. Use `MPRUI.testing.navigateRedirectProvider(target, "apple")` only when the test explicitly covers top-level navigation and provides a route stub.

If the page includes `<mpr-auth-provider-chooser>`, confirm the `providers` attribute is explicit JSON, confirm clicks emit `mpr-auth-provider:select`, confirm any `variant="icon-row"` buttons retain accessible names, and confirm authenticated UI still waits for `mpr-ui:auth:authenticated`. For email mode, confirm raw email/password values do not appear in event details, attributes, local storage, logs, or diagnostics.

## Failure Map

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Custom elements never upgrade | the bundle marker is missing or `mpr-ui-config.js` could not auto-orchestrate config application | Keep `mpr-header[data-config-url]`, `mpr-ui-config.js`, and `data-mpr-ui-bundle-src` aligned. |
| Header renders but auth controls do not work | `/config-ui.yaml` is missing or malformed | Serve the YAML config and keep the auth keys exact. |
| Header looks wrong only after adding app CSS overrides | integration tried to style `mpr-ui` internals from a local CSS file | Remove the override layer and use supported DSL attributes, slots, and config instead. |
| Auth works inconsistently across pages | template mixes `/config-ui.yaml` with manual `tauth-*` attributes or a direct `tauth.js` load | Remove the duplicate integration path and keep auth wiring in `/config-ui.yaml` only. |
| App never leaves unauthenticated state after login | app JS does not listen for `mpr-ui:auth:authenticated` | Add the documented event listeners and trigger authenticated data loading there. |
| Header is authenticated while the app still shows sign-in | the app probed its protected API before the shared lifecycle settled or inferred auth from the API response | Remove the app-owned auth inference; wait for `mpr-ui:auth:authenticated`, then hydrate the workspace. |
| Diagnostics stays blank or follows the wrong login control | the page has multiple auth surfaces and `<mpr-auth-diagnostics>` omitted or mispointed `auth-target` | Point `auth-target` and any `MPRUI.resolveAuthProfileSnapshot(...)` call at the intended auth surface. |
| Apple provider control reports a config error | the provider entry is incomplete or its return policy is unsafe | Supply the exact start path, approved label, and `current-url`, `current-origin`, or same-origin path. |
| Apple returns but the shell stays unauthenticated | the TAuth callback, cookie scope, registered origin, or session restore path is inconsistent | Align the TAuth/deployment settings and verify the configured `sessionPath`. |
| Provider chooser renders but login does not start | the chooser emits UI intent only | Use the owning header or login button for config-driven provider auth. |
| App shows authenticated UI after `mpr-auth-provider:select` | provider-choice events were mistaken for auth lifecycle events | Wait for `mpr-ui:auth:authenticated` or diagnostics authenticated state before showing protected UI. |
| Password appears in logs or event output | app code copied email form values into DOM-visible state after reading the chooser form | Keep credentials inside the immediate auth request path and never store or redispatch them. |
| UI auth appears correct but protected APIs still accept unauthenticated requests | the integration used only `mpr-ui.md` and never applied the TAuth validator/middleware contract | Open `references/contracts/tauth.md` too and implement its cookie-validation and `401` middleware steps. |
| Transition screen never clears after login | `auth-transition.completionEvent` is configured but the app never dispatches it after authenticated render/hydration | Dispatch the configured document event only after the authenticated surface is ready. |
| Transition screen stays visible only on authenticated reloads | app dispatches the completion event before `mpr-ui-config.js` finishes auto-orchestration and before the header listener is attached | Wait for `MPRUI.whenAutoOrchestrationReady()` before dispatching the completion event on startup paths that can restore an existing session immediately. |
| Startup verification misses a restored session | the test probes DOM state before the auth surface finishes its initial mirror | Wait for `MPRUI.whenAutoOrchestrationReady()` when needed and read the startup snapshot through `MPRUI.resolveAuthProfileSnapshot(target)`. |
| Shell stays signed out after refresh or Apple return | the configured session path is missing or the TAuth session cookie is unavailable | Expose the exact configured `sessionPath` on the browser-facing auth origin and align the cookie scope. |
| Template points at an MPRLab library version pin or a current `@latest` surface that lacks a required feature | obsolete lock or contract gap | Replace the pin with the literal `@latest` contract; stop and extend the shared contract when the current surface lacks the feature. |

## Stop Rules

- Stop if `/config-ui.yaml` is not app-owned and cannot be changed.
- Stop if the page cannot load CDN assets from the documented source.
- Stop if the required shell appearance cannot be expressed through the documented DSL without CSS overrides into `mpr-ui` internals.
- Stop if the app wants to introduce a second browser integration path through `tauth.js` or manual `tauth-*` attributes for a new integration.
- Stop if the app wants to bypass the documented auth events and invent its own shell contract.
- Stop if the app wants to call auth endpoints, inspect session material, probe protected APIs, or maintain its own authentication status instead of reacting to `mpr-ui`/TAuth.
- Stop if the app expects `<mpr-auth-provider-chooser>` alone to implement provider authentication, password login, account creation, reset, or linking.
- Stop if app JS reads or submits values from `<mpr-password-auth>` or `<mpr-account-panel>` instead of letting the shared controller own the action.
- Stop if Apple is enabled but the app profile does not identify the TAuth start path, tenant, registered app origin, session restore path, and return policy.
- Stop if the task expects protected-route or authenticated API behavior but `tauth.md` has not also been loaded.

## Change Checklist

- [ ] `/config-ui.yaml` exists and is browser-reachable.
- [ ] `/config-ui.yaml` is the only browser-facing `mpr-ui` config surface.
- [ ] `/config-ui.yaml` contains all three explicit provider entries and at least one enabled provider.
- [ ] Password-enabled config contains every explicit `auth.password` path.
- [ ] Every mounted account panel has every explicit `auth.account` path.
- [ ] Apple-only config uses `{ enabled: false }` for Google and contains no Google client or path settings.
- [ ] `mpr-ui.css`, GIS, `js-yaml`, and `mpr-ui-config.js` load before the bundle.
- [ ] A bundle marker with `data-mpr-ui-bundle-src` points at the literal `@latest` `mpr-ui.js` URL.
- [ ] `mpr-header` uses `data-config-url="/config-ui.yaml"`.
- [ ] Shell composition and appearance use supported DSL attributes, slots, and documented JSON payloads.
- [ ] If the app has a post-login loading gap, `<mpr-header auth-transition>` is used instead of a parallel overlay contract.
- [ ] If the task needs visible login verification, a non-production page uses `<mpr-auth-diagnostics>` instead of a custom status widget.
- [ ] Every `mpr-auth-diagnostics` instance and every `MPRUI.resolveAuthProfileSnapshot(...)` call use an explicit auth target.
- [ ] If Apple is enabled, tests prove the validated start URL, pending restore, top-level navigation, returned session restore, and absence of browser-visible callback or secret material.
- [ ] If a provider chooser is used, `providers` is explicit JSON and tests assert provider order, any icon-row accessible labels, plus `mpr-auth-provider:*` UI events.
- [ ] If the provider chooser email form is used, tests assert raw email/password values are not exposed in event detail, attributes, local storage, logs, or diagnostics.
- [ ] Shared password and account components point at the owning auth surface and create no second controller or session probe.
- [ ] Password/account tests assert request paths and headers, lifecycle results, authenticated-state requirements, and absence of secrets from browser-visible surfaces.
- [ ] Provider chooser events are not used as auth-complete signals; authenticated UI waits for `mpr-ui:auth:authenticated`.
- [ ] No integration-specific CSS file targets `mpr-ui` internals.
- [ ] The template does not load `tauth.js` in the normal integration path.
- [ ] The template does not manually set `tauth-*` auth attributes in the normal integration path.
- [ ] App JS reacts to both `mpr-ui:auth:*` events.
- [ ] App JS makes no protected workspace request before the documented authenticated lifecycle and never infers authentication from an app API response.
- [ ] If a diagnostics surface is rendered, tests assert its `data-mpr-auth-diagnostics-*` surface or mirrored profile text instead of `mpr-ui` internals.
- [ ] If `auth-transition.completionEvent` is used, app JS dispatches it after authenticated render/hydration and waits for `MPRUI.whenAutoOrchestrationReady()` on immediate startup restore paths.
- [ ] If protected routes or authenticated API behavior are in scope, `tauth.md` is also applied for server-side validation and `401` behavior.
- [ ] Template tests assert the CDN/bootstrap contract.
- [ ] Browser tests cover both shell rendering and auth-state transitions.

## Forward-Only Note

There is no application-owned browser authentication compatibility path. New and repaired integrations use `/config-ui.yaml`, `mpr-header[data-config-url]`, `mpr-ui-config.js`, the bundle marker, `<mpr-password-auth>`, and `<mpr-account-panel>`. Direct `tauth.js`, manual `tauth-*` wiring, app-owned forms, private shell probing, and application auth state machines are rejected rather than preserved.
