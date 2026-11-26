# Power Automate reference designs

**Status:** reference architecture
**Milestone:** M13

Artefacts under `power_platform/reference/automate/` describe substantively configured flows for:

| Flow | Kind | Purpose |
| --- | --- | --- |
| IT service request submission | Automated cloud | Dataverse trigger → validation → approval |
| Procurement requisition | Automated cloud | Inventory/finance gate → approval routing |
| Human approval routing | Instant cloud | Power Apps trigger → approval request |
| Approval escalation and expiry | Scheduled cloud | Pending sweep → escalate or expire |
| Workflow failure and recovery | Automated cloud | Compensate partial work; audit |
| Dynamics 365 integration | Automated cloud | Consume `nova_integrationevent` (M14) |

Each reference file documents triggers, conditions, actions, connectors, connection references, environment variables, retry policies and exception branches. These files are **not** genuine exported solutions (`official_export_validated: false` in the manifest).

Representative Power Apps designs: `power_platform/reference/power_apps/`.