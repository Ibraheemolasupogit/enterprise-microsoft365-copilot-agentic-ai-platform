# Dynamics 365 application architecture (M14)

## Purpose

Milestone 14 delivers a **local simulation** of NOVA Healthcare Services Dynamics 365 healthcare operations patterns: Customer Service cases, Field Service work orders, inventory reservation, procurement and finance commit, with idempotent consumption of M13 integration events and typed M15 outbound contracts.

## Scope boundary

| In scope | Out of scope |
| --- | --- |
| SQLite mirror at `dynamics365/runtime/dynamics_store.db` | Live Dynamics 365 tenant mutation |
| M13 `nova_integrationevent` consumption | Salesforce or ServiceNow implementation (M15) |
| Scenario B paths A (stock) and B (procurement) | Business Central deployment |

## Component map

```mermaid
flowchart LR
  M13[M13 workflow_store.db] --> Inbox[M13IntegrationInbox]
  Inbox --> CS[Customer Service]
  CS --> ORCH[Operations orchestrator]
  ORCH --> FS[Field Service]
  ORCH --> INV[Inventory]
  ORCH --> PROC[Procurement]
  ORCH --> FIN[Finance]
  ORCH --> M15[M15 outbound events]
```

## Data seeding

Inventory and finance budgets are seeded from `dynamics365/data/*.json` on scenario initialisation. Canonical enterprise identity data remains anchored to M4; no regeneration of the canonical dataset occurs in M14.

## Security model

Table permissions mirror reference security roles in `dynamics365/data/security_roles.json`, aligned with Entra role identifiers used upstream in M6–M13.

## Evidence

Runtime evidence is written to `dynamics365/output/` by `python3 -m dynamics365`.