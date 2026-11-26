# Salesforce integration architecture (M15)

**Status:** simulated · reference architecture
**Organisation:** NOVA Healthcare Services (synthetic)

Dynamics 365 Customer Service remains the **system of record** for internal NOVA service cases. Salesforce Service Cloud holds **partner-side CRM and service records** for external maintenance and equipment partners. Microsoft Dataverse (M13) persists workflow and integration events. Power Automate and Copilot Studio Operations Concierge orchestrate hand-offs without becoming competing systems of record.

## Integration alternatives

| Pattern | Typical use | Licensing / security notes | Complexity |
| --- | --- | --- | --- |
| Power Automate Salesforce connector | Citizen-integrator case sync | Power Platform per-user or per-flow licensing; OAuth; DLP policies apply | Low–medium |
| Salesforce REST API | Fine-grained upsert and composite | API-only identity; integration user with least privilege | Medium |
| Custom connector | Non-standard partner auth | Custom connector review; secret store in Azure Key Vault (reference) | Medium–high |
| Event-driven (platform events / webhooks) | Near-real-time partner updates | Additional monitoring; idempotent consumers required | High |
| MuleSoft (optional enterprise bus) | Multi-partner canonical model | Anypoint licensing; central policy enforcement | High |

**Selection criteria:** Prefer Power Automate when NOVA operators need auditable, connector-governed flows with Dataverse triggers. Prefer REST or MuleSoft when partner volume, transformation logic or canonical routing exceeds connector limits. Official product behaviour should be validated against current Microsoft Power Platform and Salesforce REST documentation before any live programme.

## Architectural centre

Microsoft 365 and Dynamics 365 remain the workplace and operational hub (ADR-001, ADR-012). Salesforce interoperability is **governed sync**, not a parallel case platform for NOVA staff.