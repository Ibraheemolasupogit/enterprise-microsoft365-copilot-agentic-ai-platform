# Purview Graph Permissions Matrix (M8)

**Status:** design-only

| Operation | API version | Permission |
| --- | --- | --- |
| GET /informationProtection/sensitivityLabels | beta | InformationProtectionPolicy.Read.All |
| GET /dataLossPreventionPolicies | beta | Policy.Read.All |
| GET /security/auditLog/queries | v1.0 | AuditLog.Read.All |

M8 evaluates policies locally; live Graph calls require approval per `docs/purview/live-purview-prerequisites.md`.