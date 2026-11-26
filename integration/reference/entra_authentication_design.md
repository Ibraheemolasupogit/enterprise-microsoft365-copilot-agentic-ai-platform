# Microsoft Entra authentication design — MCP and REST (M16)

**Status:** design-only (no live identity provider integration in M16)

| Identity | Production intent | Local M16 substitute |
| --- | --- | --- |
| Initiating user | Entra delegated access token | `FIXTURE-TOKEN-EMPLOYEE-*` Bearer values |
| MCP host / agent | Managed identity + on-behalf-of | `FIXTURE-TOKEN-MCP-HOST-OPS` + `X-NOVA-Delegated-User` |
| Integration service | App-only token with scoped API permissions | `FIXTURE-TOKEN-INTEGRATION-REST` + `X-NOVA-Initiating-User` |
| Human approver | Entra user distinct from requester | M12/M13 approval records |

Tool permission mapping aligns concierge roles (`ROLE-EMPLOYEE`, `ROLE-HELPDESK`) with Dynamics logical roles and Salesforce partner roles. Authorization is **re-evaluated** in business services; transport identity strings are never trusted without fixture or token validation.