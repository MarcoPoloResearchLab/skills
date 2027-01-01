# Ledger Integration

## Purpose

Ledger owns balances, tenant credentials, and credit reservations.
The application owns its charge policy and durable settlement state.
The browser accesses credits through authenticated application routes.

## Inputs

Require the gRPC address, managed tenant identifier, ledger identifier, and tenant bearer credential.
Keep credentials in the backend environment.
Use the current released module through the package manager's `@latest` input.

## Source Of Truth

The released Ledger protobuf defines credit RPCs.
The released service configuration defines its HTTP control plane and gRPC listener.
Managed tenants and credentials reside in Ledger's database.
Static tenant lists and plaintext secrets in service YAML are obsolete.

## Decision Procedure

1. Provision the managed tenant and credential through Ledger's control plane.
2. Set the application tenant identifier to that managed tenant's identifier.
3. Create one gRPC connection with `authorization: Bearer <tenant-credential>` metadata.
4. Keep that connection on the authorized private service network.
5. Inject the client into the application credit service.
6. Use stable idempotency keys for grants, reservations, captures, and releases.
7. Close the connection after application workers stop.

## Expected Result

Missing or invalid credentials fail authorization.
A credential cannot operate on another tenant's credits.
Repeated operations with the same idempotency key do not duplicate credit changes.
A partial search captures only the amount permitted by the application charge policy.

## Verification

Verify gRPC metadata and settlement through controlled protocol services.
Verify the released service configuration through its container entry point.
Verify the actual tenant credential separately before production activation.
Keep live balance changes within the authorized qualification scope.

## Failure Map

| Symptom | Possible cause | Action |
| --- | --- | --- |
| `Unauthenticated` | Missing or invalid bearer credential | Use the managed tenant credential. |
| Tenant rejection | Request tenant differs from credential tenant | Select the correct managed tenant identifier. |
| Configuration rejection | Obsolete `listen_addr` or static `tenants` | Use `grpc_listen_addr`, `http_listen_addr`, `auth`, and `ui`. |

## Stop Rules

If tenant identity or credential verification fails, stop live credit operations.
Do not substitute default secrets or a guessed tenant identifier.

## Change Checklist

- [ ] Require all connection and namespace inputs.
- [ ] Authenticate every RPC caller, including migration and qualification commands.
- [ ] Verify stable idempotency keys and tenant isolation.
- [ ] Verify current service configuration.
