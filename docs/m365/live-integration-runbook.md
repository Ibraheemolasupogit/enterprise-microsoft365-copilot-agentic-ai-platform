# Live Graph Integration Prerequisites (not executed in M5)

1. IG and architecture approval recorded in evidence register.
2. Set `NOVA_M365_LIVE_ENABLED=true` only in an approved dev/test tenant.
3. Use separate non-synthetic identities — **never** `STAFF-SYN-*`, `synthetic*@novahealthcare.example`, or `entra-STAFF-*`.
4. Register app with least-privilege application permissions from the permissions matrix.
5. Prefer certificate-based auth; no secrets in repository.
6. Confirm Copilot readiness gate before any Copilot licensing automation (currently **failed** in M2 engine).

M5 does not implement live HTTP. This runbook is prerequisite documentation only.