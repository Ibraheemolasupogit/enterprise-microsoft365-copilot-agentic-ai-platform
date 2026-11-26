# ADR-023 — Local Dataverse workflow simulation with SQLite persistence

**Status:** accepted
**Date:** 2026-11-26
**Milestone:** M13

## Context

M12 delivered Operations Concierge orchestration with in-memory approval state and explicit M13/M14 contracts. The programme requires durable, governed business workflows without premature live Power Platform spend or Dynamics 365 mutation.

## Decision

1. Model **reference Dataverse table contracts** in JSON; distinguish them from the **local SQLite mirror** used for persistence and tests.
2. Extend M12 `TransactionAuthorizationEngine` with a pluggable **approval backend** (in-memory default, SQLite for M13).
3. Execute service-request and procurement workflows locally with **atomic approval consumption**, idempotency keys, optimistic concurrency on approvals, and typed **M14 integration events** (`dynamics_persisted: false`).
4. Persist **`nova_actionrequest` inside the same SQLite transaction** as approval consumption, business records, audit and integration events. Rationale: a separate intake transaction left orphaned action rows after workflow rollback; co-locating intake with execution guarantees failed runs leave no untracked partial intake (idempotency replay still re-validates actor and parameters).
5. Publish **reference** Power Automate and Power Apps designs — not import-ready solution exports.

## Consequences

- Process restart survivability for workflow evidence (SQLite file under `power_platform/runtime/`).
- Dynamics 365 remains authoritative for cases and purchase orders (ADR system-of-record).
- M12 unit tests unchanged (in-memory approval path).

## Alternatives considered

| Alternative | Rejected because |
| --- | --- |
| Live Dataverse dev environment | Violates M2 gate and no cloud spend authorisation |
| Duplicate approval engine | Violates reuse of M12 contracts |
| Mutate M4 canonical dataset | Violates enterprise data boundary |