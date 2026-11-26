# Entra ID Identity Architecture (M6)

**Status:** simulated · **Milestone:** M6 — Entra ID and Zero Trust

## Purpose

Describe how NOVA models Microsoft Entra ID for the synthetic healthcare enterprise without connecting to a live tenant.

## Identity classes

| Class | Source | Examples |
| --- | --- | --- |
| Human workforce | M4 `identity.entra_users` | `entra-STAFF-SYN-00001` |
| Guest | M6 `entra/data/identity_fixtures.json` | `GUEST-SYN-PARTNER-001` |
| Administrator | M6 fixtures | `ADMIN-SYN-SEC-001` |
| Service principal | M6 fixtures | `SP-SYN-REPORTING-001` |
| Workload (managed identity) | M6 fixtures | `MI-SYN-AUTOMATION-001` |
| Agents | M4 `agent_governance.agent_definitions` | Governed via `AuthorizationService` |

Security groups referenced in onboarding and CA policies include `GRP-SYN-M365-ALL-STAFF`.

## Permission modes

- **Delegated** — user-context Graph access; least privilege per `entra/data/role_permission_matrix.json`.
- **Application** — service principal with declared application permissions only.
- **Managed identity** — workload execution identity with scoped grants; no silent elevation to user privileges.

See [ADR-011](../architecture/decisions/ADR-011-delegated-vs-application-identities.md) and [ADR-016](../architecture/decisions/ADR-016-simulated-entra-zero-trust.md).

## Code map

| Concern | Module |
| --- | --- |
| Catalogue load | `entra/identity/model.py` |
| Conditional Access | `entra/conditional_access/engine.py` |
| RBAC / PIM simulation | `entra/rbac/matrix.py`, `entra/rbac/pim.py` |
| Agent authorisation | `entra/authorization/agent.py` |
| Lifecycle | `entra/lifecycle/workflow.py` |
| Security scenarios | `entra/scenarios/runner.py` |

## Non-claims

This architecture does not prove Entra tenant configuration, PIM settings or live MFA registration rates.