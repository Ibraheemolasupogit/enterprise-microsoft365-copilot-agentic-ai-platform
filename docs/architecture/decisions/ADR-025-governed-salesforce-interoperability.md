# ADR-025 — Governed Salesforce interoperability

## Status

Accepted — implemented (local simulation)

## Context

M14 emits typed `salesforce_case_sync` outbound events without Salesforce persistence. ADR-012 assigns partner CRM authority to Salesforce whilst Dynamics 365 retains operational case ownership. The programme requires demonstrable cross-platform sync with security, idempotency and reconciliation — without live tenant spend.

## Decision

1. Implement package `salesforce/` with a **separate SQLite store** at `salesforce/runtime/salesforce_store.db`.
2. Consume `d365_outbound_event` records idempotently; acknowledge via `d365_outbound_consumption`.
3. Apply **inbound partner updates** only to `d365_partner_field_snapshot`; never reopen closed cases or mutate finance fields from partner messages.
4. Keep `LiveSalesforceConnector.ENABLED = false`; no HTTP calls or credentials in-repo.
5. Extend Dynamics schema (version 2) for outbound consumption and partner snapshots only — preserve M14 case closure semantics.
6. Ignore mutable runtime SQLite databases in Git; reconstruct stores from schemas, fixtures and module entry points.

## Consequences

- Scenario B and Scenario G evidence demonstrates governed partner coordination with deterministic audit trails.
- Live Salesforce, Power Automate import and OAuth configuration remain **design-only**.
- M16 MCP work must not duplicate this connector boundary.