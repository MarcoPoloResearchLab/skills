# LLM Proxy Client Integration

LLM Proxy is the shared provider-neutral application SDK boundary. The
application backend owns product operations and its client configuration. LLM
Proxy owns tenant authentication, provider routing, upstream credentials, and
the public request contract.

## Shared requirements

- Use the official SDK in the host runtime. Each SDK exposes the same
  OpenAPI application operation IDs, typed requests and results, and
  recovery by the original request or resource identity.
- Put connection settings and defaults in the host's existing configuration.
  Load the tenant bearer key only on the backend from the host's secret
  source. Provider credentials belong to LLM Proxy.
- Keep prompt construction, response interpretation, persistence, and product
  policy app-local. Validate operation-owned model and reasoning choices
  against the host's policy and tenant-authorized discovery.
- Construct and validate the enabled SDK at startup and inject it into the
  application service. Verify that an optional integration can start with
  the SDK absent, and report missing or incompatible packages when enabled.
- Pass a work budget through the operation's documented input. Manage caller
  cancellation and deadlines separately. Reconcile an uncertain submission by
  its original identity. Resubmit only when the SDK's explicit confirmed
  retry option applies.

## Package selection

Use the package source documented for the selected LLM Proxy release or
qualification revision. Record the exact package artifact, runtime, and
capabilities exercised. [Client guide](https://github.com/tyemirov/llm-proxy/blob/master/docs/client-guide.md#application-sdks)

| Host | Official SDK and configuration |
| --- | --- |
| Go backend | Resolve `github.com/tyemirov/llm-proxy/pkg/llmproxyclient` through Go. Use `@latest` for routine adoption of the current release. When the host uses YAML, extend the existing backend `config.yml` with one `llm_proxy` block. |
| Python backend or plugin | Install the selected `llm-proxy-client` wheel or source distribution on Python 3.11 or later. Use the existing settings and secret source. For a PAL-style plugin, use its provider environment and model metadata JSON. Load the SDK when the provider is enabled. |
| Node.js backend | Install the selected `llm-proxy-client` ESM tarball on Node.js 22 or later. Pass validated backend settings and the tenant key to the SDK. |
| iOS app | Resolve the selected Swift package and use its `LLMProxyClient` product. Supply the application origin and an access-token callback. |
| Android app | Resolve the selected `com.mprlab:llm-proxy-client` AAR and supply the application origin and a suspending access-token callback. |

For Swift and Kotlin, mount the Go application adapter under `/api/llm`.
Authenticate application sessions and authorize operations, routes, and
resource ownership in the app backend. The mobile SDK receives the application
session token. The backend authenticates to the gateway with the tenant key.

Test from a clean installed consumer through a local HTTP fixture server.
Verify authenticated requests, explicit and tenant-selected routes, typed
results, work budgets, and recovery as applicable. For native clients, also
exercise the app-to-gateway exchange and same-tenant user isolation. For package
changes, use the shared conformance suite. [Qualification record](https://github.com/tyemirov/llm-proxy/blob/master/docs/implementation/sdk-parity-plan.md#qualification-record)

## Go YAML backend example

The inputs and procedure below apply to a Go backend that already uses
`config.yml`. Other hosts use their existing configuration as described above.

### Inputs

- Exact Go client:
  - package:
    `github.com/tyemirov/llm-proxy/pkg/llmproxyclient`
  - install/update input:
    `github.com/tyemirov/llm-proxy/pkg/llmproxyclient@latest`
  - configuration API: `llmproxyclient.NewConfig`
  - client API: `llmproxyclient.NewClient`
  - request API: `llmproxyclient.NewMessagesRequest`
  - execution API: `Client.PostMessagesCompletion`
- Exact application config keys:
  - `llm_proxy.base_url`
  - `llm_proxy.secret`
  - `llm_proxy.provider`
  - `llm_proxy.model`
  - `llm_proxy.reasoning_effort`
  - `llm_proxy.request_timeout_seconds`
- Files to touch:
  - the existing canonical backend `config.yml` and its tracked example
  - the existing ignored runtime environment example or deployment secret
    declaration
  - backend config schema, loading, and validation
  - backend startup composition
  - one app-local adapter or service boundary
  - focused configuration, startup, and HTTP-boundary tests

| Input | Consumed by | Type | Required locally | Required when hosted | Notes |
| --- | --- | --- | --- | --- | --- |
| `llm_proxy.base_url` | official backend client | internal | yes | yes | Literal or environment-expanded value in the canonical YAML, never a code constant. |
| `llm_proxy.secret` | official backend client | secret reference | yes | yes | Tracked YAML contains a reference such as `${LLM_PROXY_SECRET}`, not the secret value. |
| `llm_proxy.provider` | official backend client | internal policy | yes | yes | An explicit blank value may delegate provider selection to the tenant contract; omission must not trigger a code fallback. |
| `llm_proxy.model` | official request adapter | internal policy | yes | yes | An explicit blank value may delegate model selection to LLM Proxy; otherwise the configured value is used for every applicable request. |
| `llm_proxy.reasoning_effort` | official request adapter | internal policy | yes | yes | Keep the selected effort in YAML rather than request-handler constants. |
| `llm_proxy.request_timeout_seconds` | official request adapter | internal policy | yes | yes | Positive whole seconds mapped to `MessagesRequestInput.RequestTimeoutSeconds`. |
| prompt and messages | app-owned operation | internal request data | yes | yes | Product data, not connection or routing configuration. |
| tenant secret value | backend runtime only | secret | yes | yes | Load through the application's existing ignored environment or secret store. |

### Sources

- The target application's existing backend `config.yml`.
- The target application's config loader and startup composition root.
- The released
  `github.com/tyemirov/llm-proxy/pkg/llmproxyclient` package.
- The target application's app-local LLM service or adapter.
- Focused tests that capture the official client's outbound request at a local
  fake HTTP server.

Do not treat an optional client JSON model profile, CLI flags, browser storage,
mobile configuration, or code constants as an additional application
configuration source.

### Decision procedure

1. Locate the one YAML file the backend already loads for its server, auth,
   database, and other settings.
2. If that canonical backend `config.yml` cannot be identified, stop and report
   a profile or contract gap. Do not create a second configuration hierarchy.
3. Add one strict `llm_proxy` block to that same file and its tracked example.
   Put real secret values only in the existing ignored runtime environment or
   deployment secret surface.
4. Resolve the released official client using the package manager's `@latest`
   input. Do not write a direct HTTP wrapper or pin a release as an integration
   input.
5. Add schema parsing and validation for every `llm_proxy` field. Do not add
   provider, model, reasoning, timeout, URL, or secret defaults in code.
6. Construct one validated official client during backend startup. Missing or
   invalid required configuration must stop startup.
7. Inject the client into one app-owned service, adapter, or server dependency
   graph. Do not construct clients independently in handlers.
8. Build requests with `NewMessagesRequest`. Read model, reasoning effort, and
   request work budget from the loaded YAML configuration; pass the work budget
   through `MessagesRequestInput.RequestTimeoutSeconds`.
9. Keep prompt/messages and explicitly operation-owned fields as call inputs.
   Do not let a request handler silently override configured routing policy.
10. If no public LLM-backed product operation is in scope, stop at the injected
    backend dependency and its focused adapter test. Do not invent a public
    endpoint.
11. Prove the boundary against a local fake HTTP server. A live provider call is
    separate, potentially paid verification and is not required for client
    integration.

### Configuration and request

```yaml
server:
  address: ":8080"

llm_proxy:
  base_url: "${LLM_PROXY_BASE_URL}"
  secret: "${LLM_PROXY_SECRET}"
  provider: ""
  model: "gpt-5.6-terra"
  reasoning_effort: "max"
  request_timeout_seconds: 900
```

```go
clientConfig, err := llmproxyclient.NewConfig(llmproxyclient.ConfigInput{
    BaseURL:  applicationConfig.LLMProxy.BaseURL,
    Secret:   applicationConfig.LLMProxy.Secret,
    Provider: applicationConfig.LLMProxy.Provider,
})
if err != nil {
    return err
}

proxyClient, err := llmproxyclient.NewClient(clientConfig, http.DefaultClient)
if err != nil {
    return err
}

requestTimeoutSeconds := applicationConfig.LLMProxy.RequestTimeoutSeconds
reasoningEffort := applicationConfig.LLMProxy.ReasoningEffort
request, err := llmproxyclient.NewMessagesRequest(
    llmproxyclient.MessagesRequestInput{
        Messages:              messages,
        Model:                 applicationConfig.LLMProxy.Model,
        ReasoningEffort:       &reasoningEffort,
        RequestTimeoutSeconds: &requestTimeoutSeconds,
    },
)
if err != nil {
    return err
}

result, err := proxyClient.PostMessagesCompletion(ctx, request)
```

Construct the official client once in the backend composition root and inject
it into the app-owned operation. The completion result exposes the text and
available route, identity, and usage metadata.

### Expected result

- Backend startup loads and strictly validates one `llm_proxy` block from its
  existing `config.yml`.
- The backend constructs one official client and makes it available through its
  normal dependency graph.
- Changing a configured provider, model, reasoning effort, or request work
  budget changes the captured official request without a code change.
- The request work budget becomes the official
  `X-LLM-Proxy-Request-Timeout-Seconds` header through
  `MessagesRequestInput.RequestTimeoutSeconds`.
- No application code constructs a competing `/v2` HTTP request.
- No browser or mobile bundle contains the tenant secret or routing settings.
- Missing or invalid required configuration fails before the backend begins
  serving.

### Verification

For a Go backend:

```bash
# confirm the official dependency is resolved
go list -m github.com/tyemirov/llm-proxy

# locate the one application-owned YAML block
rg -n \
  '^llm_proxy:|^[[:space:]]+(base_url|secret|provider|model|reasoning_effort|request_timeout_seconds):' \
  configs/config.yml

# confirm official construction and request APIs are used
rg -n \
  'llmproxyclient\.(NewConfig|NewClient|NewMessagesRequest)|\.PostMessagesCompletion\(' \
  .

# run focused and repository gates
go test ./... -run 'Test.*LLMProxy' -count=1
go test ./...
go vet ./...
go mod verify
```

The focused test must use a local fake HTTP server and assert:

- the path and query generated by the official client
- tenant-key authentication through the bearer header and a URL free of
  credentials
- provider and model selection
- reasoning effort
- `X-LLM-Proxy-Request-Timeout-Seconds`
- response and error propagation

Also run the target repository's integration tests that cover this boundary,
selected by name. Its CI gate runs only inside delivery. A unit test
that only proves YAML decoding is not sufficient.

### Failure map

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| LLM Proxy has its own app-side YAML or JSON file | a parallel configuration hierarchy was introduced | Move all client settings into one `llm_proxy` block in the existing backend `config.yml` and delete the competing path. |
| Provider, model, reasoning, URL, or timeout is a code constant | policy leaked into implementation | Add the field to `llm_proxy`, validate it at startup, and pass the loaded value to the official client or request. |
| Backend posts directly to `/v2` | a hand-written transport bypasses the released client | Use `NewConfig`, `NewClient`, `NewMessagesRequest`, and `PostMessagesCompletion`. |
| Dependency exists but no startup object owns it | package installation was mistaken for integration | Construct once at startup, inject it into the app dependency graph, and add an HTTP-boundary test. |
| Backend starts with missing or malformed LLM settings | config validation is optional or deferred | Validate the complete block before serving and fail startup. |
| Long request stops before the configured proxy work budget | caller or transport deadline is shorter than the request-scoped budget | Map the YAML value to `RequestTimeoutSeconds` and review caller cancellation independently. |
| Browser or mobile code knows the tenant secret | the trust boundary is inverted | Move all LLM Proxy calls and secret ownership to the backend. |
| Test requires a live provider completion | transport wiring and provider behavior were conflated | Prove client wiring with a local fake server; make live verification a separate explicitly authorized step. |

### Stop rules

- Stop if the target application's canonical backend `config.yml` cannot be
  identified.
- Stop if the target runtime has no released official client that covers the
  required operation; classify that as a contract gap instead of writing a
  fallback HTTP client.
- Stop if a browser or mobile runtime is expected to receive the tenant secret
  or provider credentials.
- Stop if required provider/model delegation policy is unknown; do not invent a
  code default.
- Stop before adding a public LLM endpoint when the product operation and
  authorization contract are not part of the task.
- Stop before a live provider call unless that separate, potentially paid
  verification is explicitly authorized.

### Change checklist

- [ ] The released official client is resolved through the package manager's
      `@latest` input.
- [ ] The existing backend `config.yml` owns the only `llm_proxy` block.
- [ ] The tracked YAML contains only a secret reference.
- [ ] URL, provider, model, reasoning effort, and request work budget are absent
      from code constants.
- [ ] Startup strictly validates configuration and constructs one client.
- [ ] The client is injected into an app-owned service or server dependency
      graph.
- [ ] Requests use `NewMessagesRequest` and `PostMessagesCompletion`.
- [ ] The configured work budget maps to
      `MessagesRequestInput.RequestTimeoutSeconds`.
- [ ] Browser and mobile runtimes do not receive LLM Proxy secrets or routing
      configuration.
- [ ] A fake-server boundary test proves the official request and error path.
- [ ] The affected repository integration tests pass.
