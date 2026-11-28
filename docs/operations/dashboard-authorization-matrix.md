# Dashboard authorisation matrix (M22)

| Role | Operations dashboard | Security incidents | Restricted audit | Approvals | Financial | Partner | Credentials |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Employee | Restricted service-health summary (HTTP 200) | Denied | Denied | Denied | Denied | Denied | Never rendered |
| Executive (ROLE-EXEC-OPS) | Executive overview | Summary only | Denied | Denied | Summary only | Summary only | Never rendered |
| Operational administrator (ROLE-HELPDESK / ROLE-IT-OPERATIONS) | Full operations | Operational summary | Metadata only | Metadata only | Denied | Metadata only | Never rendered |
| Security analyst | Not implemented as separate role — use IT operations or native Defender | Native Defender is authoritative | Denied in custom app | Denied | Denied | Denied | Never rendered |
| Finance (ROLE-FINANCE-ANALYST) | Denied (HTTP 403) | Denied | Denied | Denied | Denied | Denied | Never rendered |
| Unauthenticated | Denied (HTTP 401) | Denied | Denied | Denied | Denied | Denied | Never rendered |

M19 session, CSRF and fixture authentication controls are unchanged. Historical JSON artefacts are labelled `synthetic` and `live_tenant_health_claimed: false`.