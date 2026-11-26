# Data Dictionary (summary)

**Schema version:** 1.0.0
**Machine schema:** `enterprise/schemas/canonical_schema.json`

| Entity | ID pattern | Key fields |
| --- | --- | --- |
| Site | `SITE-SYN-##` | name, city, country |
| Employee | `STAFF-SYN-#####` | department_id, site_id, persona_id |
| Entra user | `entra-STAFF-...` | user_principal_name, mfa_registered |
| Device | `DEV-SYN-#####` | compliance_state, managed_by_intune |
| Knowledge document | `DOC-SYN-####` | sensitivity_label, authorised_for_copilot_grounding |
| Service case | `CASE-SYN-*` | queue_id, status, opened_at |
| Work order | `WO-SYN-#####` | engineer_id, case_id |
| Purchase order | `PO-SYN-###` | amount_gbp, status |
| Salesforce account | `SF-ACC-SYN-###` | name |
| Partner | `PARTNER-SYN-###` | name |
| Cross-platform mapping | `MAP-SYN-###` | salesforce_account_id, dynamics_partner_id |
| Agent | `AGENT-SYN-*` | owner personas, status |

Full records reside in the canonical JSON export.