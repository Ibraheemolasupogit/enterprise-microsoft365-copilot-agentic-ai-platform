# Salesforce security and data governance (M15)

**Status:** reference architecture — no live Salesforce security configuration claimed.

## Controls

- **Least-privilege integration identity** with OAuth client-credentials reference pattern (`salesforce/data/security_roles.json`).
- **Partner-specific access boundaries** — partners may only update allowlisted fields on cases they own.
- **Deny-by-default outbound field allowlists** before payload construction.
- **Integration identity versus initiating user** — connector operations require `initiating_user_employee_id` (M6 pattern).
- **Power Platform DLP** — Salesforce connectors must sit inside NOVA connector allowlists (reference only).
- **Audit and correlation** — `sf_integration_history` and Dynamics `d365_auditrecord` retain synthetic correlation evidence.

## Negative testing (automated)

Repository tests cover sensitive-field leakage, unauthorised partners, cross-account access, duplicate events, deferred acknowledgement, stale sequences and finance field rejection.

## Data residency

Partner CRM data residency remains the partner organisation's responsibility; NOVA exports only minimised operational fields required for maintenance coordination (synthetic programme narrative).