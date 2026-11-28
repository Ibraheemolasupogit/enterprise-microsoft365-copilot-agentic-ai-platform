# Rollback and recovery strategy

| Component | Technical rollback | Business compensating action |
| --- | --- | --- |
| Source code | Git revert / tag checkout | N/A |
| Configuration | Redeploy prior manifest snapshot | May require manual tenant alignment |
| Agent instructions | Restore prior package version in Git | Review in-flight conversations |
| Model / prompt | Foundry config rollback (authorised env) | Re-evaluate quality |
| Managed Power Platform solution | Limited — uninstall/import prior managed version | Data migration review |
| SQLite simulation stores | Delete runtime DB / restore snapshot | Transactions may persist in M13 store until reset |
| External Salesforce/Dynamics | Event replay compatibility (M15) | Partner notification |

Local demonstration: `platform_alm/rollback.py` captures manifest artefact snapshots under `platform_alm/runtime/rollback_snapshots/`.