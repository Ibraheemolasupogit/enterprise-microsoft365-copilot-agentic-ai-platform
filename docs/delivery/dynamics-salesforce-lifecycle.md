# Dynamics 365 and Salesforce lifecycle mapping

## Dynamics 365 (internal authority)

- Customer Service, Field Service and reference finance/SCM integrations (M14).
- Configuration promoted via Dataverse solution components; transactional data excluded from ALM packages.
- Security roles and workflow dependencies tracked in solution inventory.

## Salesforce (external partner boundary)

- Outbound/inbound contracts versioned with integration schema compatibility checks.
- Sandbox-to-production promotion requires partner-account isolation validation (M15).
- Rollback preserves event compatibility; compensating transactions may be required.

Salesforce is **not** the internal service-case system of record.