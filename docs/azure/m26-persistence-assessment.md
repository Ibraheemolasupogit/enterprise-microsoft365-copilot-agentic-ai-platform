# M26 persistence and reliability assessment

**Status:** design-only  
**Milestone:** M26

## SQLite usage

| Store | Path (local) | Cloud container path |
| --- | --- | --- |
| Integration workflow | `integration/runtime/integration_workflow.db` | `/var/nova/data/sqlite/integration_workflow.db` |
| A2A orchestration | `multi_agent/runtime/orchestration_store.db` | `/var/nova/data/sqlite/orchestration_store.db` |
| Durable ops ledger | `integration/runtime/durable_operations.db` | `/var/nova/data/sqlite/durable_operations.db` |

## Temporary deployment boundary

- **Single replica** (`maxReplicas: 1`) — required for SQLite writer safety.
- **Ephemeral filesystem** — data is lost on revision replacement, scale-to-zero cold start, or container recycle.
- **Read-heavy dashboards** continue to serve static JSON under `enterprise_operations/output/` bundled in the image.

## Restart and scale-to-zero

| Event | Behaviour |
| --- | --- |
| Process restart | In-memory approvals (M12 backend) cleared; SQLite files persist until pod deletion |
| Scale to zero | Cold start; SQLite retained on same replica filesystem |
| New revision | New container instance — **ephemeral DB reset** unless external volume added (not in M26 scope) |

## Enterprise migration path

Move workflow and orchestration stores to **Azure SQL** or **Cosmos DB** with explicit migration ADR; do not mount SQLite on Azure Files for multi-writer workloads without proven exclusive writer semantics.