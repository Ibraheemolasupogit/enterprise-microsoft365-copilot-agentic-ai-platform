# Canonical Entity Relationships

**Milestone:** M4
**Status:** reference architecture

```mermaid
erDiagram
  SITE ||--o{ DEPARTMENT : hosts
  DEPARTMENT ||--o{ EMPLOYEE : employs
  EMPLOYEE ||--|| ENTRA_USER : synced_to
  ENTRA_USER ||--o{ LICENCE_ASSIGNMENT : has
  ENTRA_USER }o--o{ ENTRA_GROUP : member_of
  EMPLOYEE ||--o{ DEVICE : uses
  SERVICE_CASE ||--o| DEVICE : concerns
  SERVICE_CASE ||--o{ WORK_ORDER : triggers
  WORK_ORDER ||--o{ MAINTENANCE_RECORD : records
  SERVICE_CASE ||--o{ PURCHASE_REQUISITION : may_create
  PURCHASE_REQUISITION ||--o| PURCHASE_ORDER : becomes
  PURCHASE_ORDER ||--o{ APPROVAL_REQUEST : requires
  SALESFORCE_ACCOUNT ||--o{ SALESFORCE_CONTACT : has
  SALESFORCE_ACCOUNT ||--|| PARTNER_ORGANISATION : maps_via
  PARTNER_ORGANISATION ||--o{ SERVICE_CASE : partner_cases
  AGENT_DEFINITION ||--o{ AGENT_EXECUTION : runs
  AGENT_EXECUTION ||--o{ AGENT_TOOL_INVOCATION : invokes
  AGENT_EXECUTION ||--o{ AUDIT_EVENT : correlates
  KNOWLEDGE_DOCUMENT }o--|| SHAREPOINT_RESOURCE : stored_in
```

Microsoft 365 remains the collaboration and identity hub; Dynamics 365 holds operational cases; Salesforce holds partner CRM authority pre-sync (ADR-012).