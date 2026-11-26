# ADR-024 — Local Dynamics 365 healthcare operations simulation

## Status

Accepted — implemented (local simulation)

## Context

M13 persists workflow outcomes and emits integration events with `dynamics_persisted: false`. The programme requires durable Dynamics 365 patterns for Customer Service, Field Service, supply chain and finance without live tenant spend or mutation.

## Decision

1. Implement package `dynamics365/` with a **separate SQLite store** at `dynamics365/runtime/dynamics_store.db`.
2. Consume M13 `nova_integrationevent` records **idempotently** and mark persistence via `WorkflowDatabase.mark_integration_event_persisted`.
3. Model Scenario B resolution paths: **path A** stock reservation (`INV-SYN-BATTERY-07`) and **path B** procurement (`INV-SYN-MOTHERBOARD-07`) with finance amounts in **integer minor GBP units**.
4. Emit **typed M15 outbound contracts** only; no Salesforce implementation in M14.
5. Keep M4 canonical checksum and M2 gate metrics unchanged.

## Consequences

- Operators can rehearse end-to-end M7→M14 correlation without cloud licences.
- Live Dynamics 365, Business Central and Customer Voice remain **planned** or **design-only**.
- Transaction integrity tests extend M13 patterns to inventory concurrency and finance invoice matching.