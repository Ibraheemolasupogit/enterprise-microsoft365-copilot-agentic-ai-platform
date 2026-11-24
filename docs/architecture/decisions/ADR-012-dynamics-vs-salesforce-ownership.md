# ADR-012 — Dynamics 365 versus Salesforce System Ownership

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

M2 Salesforce sync uses CSV/desktop flow with named credentials. Dynamics holds contact centre cases; Salesforce holds partner CRM.

## Decision

1. **Dynamics 365** is system of record for **NOVA operational customer service and field workflows** in programme scope.
2. **Salesforce** remains system of record for **partner/commercial CRM** subset; interoperate via governed API integration (M15), not CSV as target pattern.
3. **Microsoft 365** remains collaboration and Copilot hub — neither CRM replaces Teams/SharePoint.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Salesforce as primary | Conflicts ADR-001 centre of gravity |
| Dual write both | Data conflict and IG burden |

## Security, cost, limitations

- Security: sync service account least privilege; no PHI in partner sync.
- Cost: dual licence estates continue; integration engineering cost.
- Limitation: Full ERP/finance authority may remain legacy until Dynamics Finance exits pilot.

## Revisit when

- Partner volume or workflow complexity breaks chosen sync pattern (evidence from M15), or organisation retires Salesforce for a domain.