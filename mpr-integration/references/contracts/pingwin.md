# Pingwin Integration

## Purpose

Pingwin owns notification delivery and managed tenant email settings.
The application owns its explicit candidate-request and completion-email policies.

## Inputs

Require the gRPC address, tenant API key, and explicit enable flag.
Bind each client to one application tenant and its approved Pingwin tenant.
Use `github.com/tyemirov/pinguin/pkg/client` from the current released module.
Resolve the module through the package manager's `@latest` input.
Keep the API key and SMTP credentials outside browser configuration.
Keep connection settings and message policy in the application's canonical backend configuration.

## Source Of Truth

The released client and protobuf define the notification contract.
The source contract uses `pingwin.NotificationService`.
Verify that the released client and selected service use this contract before deployment.
Select a service that supports the released client contract.

Pingwin's managed database owns tenant identity and delivery configuration.
The service configuration owns listeners, database location, encryption, and control-plane authentication.
Static tenant lists and the shared `grpcAuthToken` are obsolete.

## Decision Procedure

1. Provision the managed tenant, delivery settings, and tenant API key through Pingwin's control plane.
2. Set the application's explicit email enable flag.
3. If emails are enabled, construct the official client with address, API key, connection timeout, and operation timeout.
4. Inject the client through the application notification adapter.
5. Commit the recipient, content, link, and message identity before dispatch.
6. Keep each notification identifier that Pingwin returns, also for responses with an errored status.
7. Read status through `GetNotificationStatus` with the stored identifier.
8. Close the client after workers stop.

```go
import pingwinclient "github.com/tyemirov/pinguin/pkg/client"

settings, err := pingwinclient.NewSettings(address, apiKey, 10, 30)
```

The client sends one `authorization: Bearer <api-key>` value.
Do not send a caller-selected tenant field or `x-tenant-id` header.
Pingwin determines the tenant from the API key.

The released client uses plaintext gRPC transport.
Use a private network or an approved tunnel for that connection.
Client construction creates a lazy connection. It does not prove service reachability or credential acceptance.
The released client stores the connection timeout but does not apply it.

`SendNotification` uses the caller's context. Apply the operation timeout to that context.
`GetNotificationStatus` uses its own background context with the configured operation timeout.
Wait until an active status request is completed before client shutdown.

## Delivery Status And Retries

Pingwin owns provider dispatch and its retry schedule.
The application owns durable message intents, attempt history, and the decision to request another send.

| Pingwin status | Meaning for the application |
| --- | --- |
| `QUEUED` | Pingwin retains the notification for dispatch. |
| `SENT` | The provider accepted the message. Recipient receipt remains unconfirmed. |
| `ERRORED` | Pingwin reports an error and can retry the stored notification. |
| `CANCELLED` | Pingwin reports cancellation of the retained notification. |
| `UNKNOWN` | The available result does not show delivery. |

Keep `retry_count` and the optional `provider_message_id` with each status observation.
A queued notification can have no provider identifier.
The status API has no explicit result for exhausted retries.

The send request has no idempotency key.
Application deduplication prevents repeated local intent creation. It does not make the external send idempotent.
Pingwin can send the message to the provider before it stores the notification.
A timeout, connection loss, or internal error can cause an uncertain result without an identifier.

Record that uncertainty. Complete reconciliation before a new send.
Retry a send only when the available evidence shows that Pingwin did not accept it.
If an identifier exists, read its status. Keep the same notification.

`SendNotificationAndWait` combines one send with status reads.
It does not retry message delivery or resolve an uncertain send.
Use separate dispatch and status reads when the application must keep durable progress across restarts.

## Expected Result

Disabled notification policy produces no notification requests.
Invalid API keys fail authorization.
Pingwin returns a notification identifier for an accepted request. A new status observation can include the provider identifier.
SMTP delivery requires separate live acceptance.

## Verification

Verify metadata, request fields, response identifiers, and rejected credentials through a controlled gRPC service.
Verify duplicate intents, lost send responses, status failures, restarts, tenant isolation, and worker shutdown.
Verify that a retained identifier prevents another send when status reads fail.
Verify that uncertain sends remain visible and cannot trigger automatic duplicate delivery.
Run the released Pingwin doctor against service configuration.
Use an approved recipient for an explicitly authorized live email test.

## Failure Map

| Symptom | Possible cause | Action |
| --- | --- | --- |
| `Unauthenticated` | Invalid tenant API key | Verify the managed tenant credential. |
| Configuration rejection | Old shared token or static tenant configuration | Use the current managed-tenant contract. |
| No completion email | Disabled policy or failed delivery | Inspect the explicit flag and durable notification result. |
| Lost send response | The provider can have accepted the message | Retain an uncertain result and reconcile the attempt. |
| `ERRORED` with an identifier | Pingwin can still retry | Read the retained notification status. |
| Failed status read | The last observation is historical evidence. The current status is unknown. | Retain the identifier and retry the status read. |

## Stop Rules

If the enable policy or tenant credential is unknown, stop live delivery.
Do not move SMTP delivery into the application.

## Change Checklist

- [ ] Require the explicit enable policy.
- [ ] Use the official API-key client.
- [ ] Remove obsolete token and tenant inputs.
- [ ] Verify disabled, accepted, and rejected notification paths.
- [ ] Retain exact message intents, all returned identifiers, and status history.
- [ ] Verify safe retry handling and uncertain results without duplicate dispatch.
- [ ] Verify the selected private network or tunnel separately from local protocol tests.
