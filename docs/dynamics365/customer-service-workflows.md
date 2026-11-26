# Customer Service workflows (M14 simulation)

## Case creation from M13

Approved service requests in the M13 workflow store emit `service_case_create_request` integration events. M14 consumes these events idempotently:

1. Claim consumption row in `d365_integration_consumption`.
2. Insert `d365_case` with SLA due times from `sla_rules.json`.
3. Mark M13 event `dynamics_persisted = 1`.

Duplicate consumption returns the existing case without double persistence.

## SLA

`SlaEngine` maps category and queue to response and resolve due timestamps. Clinical endpoint failures on `QUEUE-SYN-DESKTOP` use rule `SLA-ENDPOINT-DESKTOP` (high priority).

## Authorisation

Integration service identity uses role `d365_integration`. End users with `nova_employee` may read own cases only; direct case creation is denied in Scenario B failure paths.