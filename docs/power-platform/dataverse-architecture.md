# Dataverse data architecture (reference)

**Status:** implemented (local SQLite mirror) / reference configuration for Dataverse
**Milestone:** M13

Logical table contracts live in `power_platform/data/dataverse_table_contracts.json`. The durable runtime store is **SQLite** (`power_platform/store/`), not a provisioned Dataverse environment.

## Authority boundaries

| Entity | Authoritative system | M13 role |
| --- | --- | --- |
| Service case | Dynamics 365 Customer Service | Staging + integration event |
| Purchase order | Dynamics 365 Finance | Staging requisition + event |
| M4 canonical identifiers | `enterprise/output/canonical_dataset.json` | Read-only joins |
| M12 actions | Operations Concierge tools | `nova_actionrequest` binding |

## Key design elements

- **Primary and alternate keys** — documented per table (for example `nova_correlationid`, `nova_idempotencykey`).
- **State machines** — service requests and requisitions follow documented transitions; approval requests include `consumed` for single-use execution.
- **Ownership** — user or team ownership with row-level checks in `power_platform/authorization.py`.
- **Validation** — separation of duties, fingerprint binding, expiry enforced via M12 approval contracts.

Official Microsoft alignment: table metadata patterns follow [Dataverse tables](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/entities) and alternate keys guidance; this repository does not claim a live Dataverse deployment.