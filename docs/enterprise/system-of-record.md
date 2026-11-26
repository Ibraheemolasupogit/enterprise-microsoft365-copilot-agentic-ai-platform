# System-of-Record Ownership

**Status:** design-only
**Machine-readable:** `enterprise/schemas/system_of_record_mapping.json`

| Domain | System of record | Notes |
| --- | --- | --- |
| Identity | Microsoft Entra ID | ADR-011 |
| Collaboration | SharePoint / Teams | M365 centre ADR-001 |
| Operational cases | Dynamics 365 Customer Service | Not clinical EPR |
| Field service | Dynamics 365 Field Service | |
| Procurement workflow | Dataverse (staging) | |
| Purchase orders | Dynamics 365 Finance (pilot) | |
| Partner CRM | Salesforce | Synced to Dynamics partner entity ADR-012 |
| Agents (target) | NOVA agent registry | Planned M12/M19 |
| Audit | M365 Unified Audit Log | Synthetic correlation IDs only |

Clinical EPR is never authoritative in this portfolio.