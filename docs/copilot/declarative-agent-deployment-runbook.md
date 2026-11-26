# Declarative agent deployment runbook (reference)

**Milestone:** M11
**Status:** reference architecture · **live deployment denied**

This runbook describes how an authorised NOVA programme team would deploy the Policy Knowledge Assistant. **No step in this repository executes live deployment.**

## 1. Developer environment

- Node.js LTS and **Microsoft 365 Agents Toolkit** (or Teams Toolkit with declarative agent support) on a managed developer workstation.
- Clone this repository; validate package locally:

```bash
python3 -m copilot
python3 -m unittest tests.test_knowledge_agent -v
```

- Confirm `copilot/output/declarative_agent_package_validation.json` shows `structural_validation_passed: true` and `official_json_schema_validated: false` until Agents Toolkit or `jsonschema` validation against Microsoft-hosted schemas is run.

## 2. Prerequisites

| Prerequisite | Programme state (M11) |
| --- | --- |
| M2 Copilot readiness gate | **Failed** (26 blockers) |
| Copilot rollout authorization | **Deny** (`CopilotRolloutAuthorization`) |
| Human change approval | Required — not recorded |
| Copilot licences | Not assigned in synthetic dataset |
| Entra app registration | Tenant-specific — **not fabricated here** |
| SharePoint governed library | Reference `LIB-SYN-GOVERNED` only |

## 3. Tenant and licensing

- Microsoft 365 E3/E5 with Copilot add-on for pilot cohorts (see `docs/copilot/capability-and-licensing.md`).
- Administrative roles: Global Administrator (PIM), SharePoint Administrator, Teams Administrator for agent publication.

## 4. Knowledge source configuration

1. Publish policy documents to the governed SharePoint site (production content outside this repo).
2. Map SharePoint item IDs into `declarativeAgent.json` `OneDriveAndSharePoint` capability — **empty in M11 by design**.
3. Align Purview labels and `authorised_for_copilot_grounding` with IG policy.

## 5. Manifest validation

1. Validate Teams manifest v1.19 and declarative agent schema v1.0 in Agents Toolkit.
2. Re-run repository validator after populating tenant-specific IDs.
3. Ensure **zero mutating actions** for read-only knowledge agent.

## 6. Administrative approval

- Record change approval per organisational change control.
- Confirm M2 blockers remediated or explicitly accepted for limited pilot.
- Re-run `CopilotRolloutAuthorization` with `human_change_approval: true` only when gate criteria are met.

## 7. Pilot deployment and rollback

| Step | Action |
| --- | --- |
| Pilot | Sideload or deploy to named Teams scope for approved cohort |
| Monitor | Purview audit, agent execution logs, oversharing assessment |
| Rollback | Remove agent from app catalogue; revoke app registration consent; disable SharePoint capability |

Rollback criteria align with M9 `pilot_operating_model.json` (DLP regression, security incident, funding withdrawal).

## 8. M11 programme limitation

`copilot/output/knowledge_agent_deployment_readiness.json` records `live_deployment_permitted: false`. Do not deploy to a production tenant until governance authorises and the M2 gate passes with evidence.