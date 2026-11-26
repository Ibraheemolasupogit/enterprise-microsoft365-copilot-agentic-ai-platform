# Live Entra Integration Prerequisites

**Status:** planned — **not authorised in M6**

M6 deliverables are local simulators only. Before any live Entra integration:

1. **IG approval** — documented dev/test tenant, data handling and break-glass policy.
2. **Copilot gate evidence** — M2 gate remains failed; do not use live identity changes to imply Copilot readiness.
3. **Separate credentials** — no `STAFF-SYN-*`, `entra-STAFF-*` or `@novahealthcare.example` in live directories (see `docs/m365/live-integration-runbook.md`).
4. **Read-only first** — inventory and report-only Conditional Access alignment before write automation.
5. **Evidence register** — new EV entries with actual Graph export paths; no fabricated pass rates.

## Out of scope for M6

- PIM activation against production
- Conditional Access deployment or tampering
- Guest invitation to production tenants
- Agent service principal provisioning in Azure

When authorised, extend the M5 live Graph runbook with Entra-specific permission reviews and change windows.