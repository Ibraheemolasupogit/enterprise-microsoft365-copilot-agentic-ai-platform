# M27–M28 screenshot capture and evidence guide

**Status:** prepared (M26) — captures occur only from live Azure during authorised M27–M28.

## Mandatory evidence (no placeholders)

| # | Evidence | Route / action | Identity | Expected outcome |
| --- | --- | --- | --- | --- |
| 1 | Resource group | Azure Portal | Operator | `rg-nova-m28-{env}-uksouth` with cost/teardown tags |
| 2 | Container Registry | Azure Portal | Operator | Basic SKU, image digest matches CI build |
| 3 | Healthy revision | Container Apps | Operator | Probes green on `/healthz` and `/readyz` |
| 4 | HTTPS application | `/ui?section=overview` | Entra user | NOVA branding, environment badge |
| 5 | Agent interaction | `/ui?section=agent` | `Nova.Employee` | Deterministic concierge reply + trace |
| 6 | MCP execution | Clinical laptop message | Employee | Trace shows `mcp_tool` phase |
| 7 | A2A delegation | Same workflow | Employee | Trace shows `a2a_delegation` rows |
| 8 | Human approval | `/ui?section=approvals` | Helpdesk approver | Approve/deny enforced |
| 9 | Dashboards | `/ui/operations`, `/v1/operations/dashboard` | Role-mapped | Redaction visible per role |
| 10 | Azure Monitor | Log Analytics | Operator | Correlation-id query returns rows |
| 11 | Rollback | `scripts/azure-rollback.sh` | Operator | Prior revision active |
| 12 | Cost Management | Cost Management blade | Operator | Charges within agreed envelope |
| 13 | Teardown | Empty resource group | Operator | Guarded deletion complete |

## Demonstration prompts

- What is the compliance status of my assigned device?
- Find the applicable device replacement policy.
- My clinical laptop has failed. What should I do?
- Check the current service request status.
- Summarise operational service health.
- Identify procurement or service workflow items requiring approval.

Correlate screenshots with `correlation_id` values from JSON logs and `m26_assurance_gate.json` build metadata where applicable.