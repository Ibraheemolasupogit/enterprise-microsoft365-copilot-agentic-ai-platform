# Delegation and task-access signing lifecycle (local)

**Status:** tested synthetic boundary — **not** production cryptographic trust infrastructure

## Runtime material

- **Delegation HMAC key:** environment variable `NOVA_A2A_DELEGATION_SIGNING_KEY` (synthetic; never commit predictable literals).
- **Initialization:** tests and Scenario F set ephemeral keys; GitHub Actions jobs use `scripts/provision_ephemeral_delegation_signing_key.py` once per job; production would use Entra workload identity / managed HSM (planned).
- **Rotation:** restart processes with new key; replay stores are local SQLite under `multi_agent/runtime/` (gitignored).

## Assertion claims (delegation)

Issuer (`issuer_agent_id`), initiating actor, coordinating agent, receiving specialist (`audience`), permitted operation (`skill:*`), resource scope, correlation identifier, expiry, unique assertion identifier — verified in `DelegationEnvelopeAuthority.verify`.

## Task access

Coordinator-only signing keys (`task_access_signing_fixture_keys`). `get_task` assertions may replay for polling; `cancel_task` assertions are single-use (`TaskAccessReplayStore`).

## Future Entra boundary

Workload identity would replace fixture keys; audience would bind specialist endpoint URLs from governed registry; Microsoft Entra token validation would supersede local HMAC.
