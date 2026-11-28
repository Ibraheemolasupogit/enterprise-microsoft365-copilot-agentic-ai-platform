# Power Platform ALM reference

**Status:** reference descriptors and local validation only

Inventory: `platform_alm/data/power_platform_solutions.json`. Validation: `platform_alm/power_platform_inventory.py`.

## Solution boundaries

| Solution | Scope |
| --- | --- |
| NOVA_Core_Workflows | Dataverse tables, human approval Automate references |
| NOVA_Operations_Concierge | M12 orchestration components |
| NOVA_Dynamics_Healthcare | M14 customer service simulation artefacts |
| NOVA_Salesforce_Interop | M15 external CRM contract |

Managed versus unmanaged: development uses **unmanaged** solutions in design; production promotion expects **managed** layers — not exported in M21.

PAC CLI integration patterns are documented for future authorised environments. **No fabricated solution zip exports.**