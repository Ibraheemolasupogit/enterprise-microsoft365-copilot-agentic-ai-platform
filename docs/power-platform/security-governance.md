# Power Platform security and governance

**Status:** design-only (live tenant) / implemented (local authorisation mirror)
**Milestone:** M13

## Local authorisation mirror

`power_platform/authorization.py` enforces:

- Table-level permissions per security role (`power_platform/data/security_roles.json`)
- Row ownership and business-unit scope
- Sensitive field restrictions (for example estimated procurement amounts)
- Connector identity rule: workflow connectors must act on behalf of the initiating user (`CONNECTOR_CANNOT_ESCALATE_ACTOR`)

## Live Power Platform prerequisites (not executed)

| Control | Notes |
| --- | --- |
| DLP policies | Classify Dataverse, Outlook, Dynamics connectors per environment |
| Environment strategy | Default, dev/test, production with service principals segregated |
| Managed vs unmanaged | Production changes via managed solutions and pipeline |
| ALM | Solution-aware CI/CD; no direct edit in production |
| Licensing | Power Automate per-user/per-flow, Dataverse capacity, premium connectors |

Preserves M11 knowledge restrictions (read-only agent corpus) and M12 transaction controls (approval before mutation).