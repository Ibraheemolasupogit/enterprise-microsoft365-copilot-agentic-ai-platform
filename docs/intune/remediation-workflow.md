# Endpoint Remediation Workflow (simulated)

## Scenario B — clinical laptop failure

1. **Failure detected** — Anchor device `DEV-SYN-00007` (non-compliant in M4 narrative).
2. **Compliance assessment** — `CompliancePolicyEngine` evaluates encryption, OS, risk and evidence freshness.
3. **Access decision** — `EntraIntuneIntegration` passes compliance into M6 CA (`CA-REQ-COMPLIANT-M365-001` for high-sensitivity apps).
4. **Unauthorized attempt blocked** — Employees cannot remediate without approval (`REMEDIATION_REQUIRES_APPROVED_TROUBLESHOOTING`).
5. **Approved troubleshooting** — Helpdesk role requests remediation with idempotency key.
6. **Simulated remediation** — Local state patch only; no live wipe or retire.
7. **Reassessment** — Compliance engine re-runs; access restored when `compliant` and evidence fresh.

## Unresolved path

When `auto_remediate=False`, the workflow emits a **Dynamics 365 service case contract stub** (`planned_m14`) and escalates to queue `QUEUE-SYN-IT-SUPPORT`.

## Audit and idempotency

Lifecycle operations append to `intune/simulation/device_state.json` (gitignored at runtime). Idempotency keys prevent duplicate remediation requests in tests and CI.

## Honesty

No claim of live Intune remediation or service desk ticket creation in M7.