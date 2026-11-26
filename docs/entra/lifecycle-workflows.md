# Identity Lifecycle Workflows (Simulated)

**Module:** `entra/lifecycle/workflow.py`
**State:** `entra/simulation/lifecycle_state.json` (gitignored)

## Events

| Event | Purpose |
| --- | --- |
| `joiner` | Validates M5 onboarding plan, CA pre-check, group entitlements |
| `mover` | Department transfer with permission reassessment |
| `leaver` | Disable account, revoke sessions, group removal, licence release |
| `guest_expiry` | Partner guest access expiration |
| `privilege_revocation` | Simulated role removal |

All plans default to `dry_run: true`. `execute_simulated` writes audit records only.

## Idempotency

`execute_simulated(..., idempotency_key=...)` returns `idempotent_replay` when the key was already applied — mirroring M5 onboarding simulation semantics.

## Reconciliation

Lifecycle plans set `canonical_dataset_mutated: false` in output. HR approval is required for joiner and leaver paths unless explicitly overridden in tests.

## Audit

Each simulated execution appends structured entries via `EntraSimulationState` including timestamp, event, subject and idempotency key.