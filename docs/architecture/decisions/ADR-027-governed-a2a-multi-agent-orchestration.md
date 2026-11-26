# ADR-027 — Governed A2A multi-agent orchestration

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M16 delivered genuine local MCP stdio and REST integration. M12 Operations Concierge provides deterministic orchestration without live Copilot Studio execution. The programme requires **multi-agent delegation** with durable task state, specialist boundaries, and honest distinction between protocol completion and committed business effects.

## Decision

1. Implement **`multi_agent/`** using the official **`a2a-sdk==1.3.1`** (JSON-RPC, protocol 1.0) for loopback specialist agents; Operations Concierge (`AGENT-SYN-OPS`) remains a deterministic coordinator (not an unconstrained LLM).
2. Maintain a **governed agent registry** with endpoint allowlisting, capability contracts, delegation depth limits and cycle detection.
3. Persist orchestration and task lifecycle in **SQLite** (`multi_agent/runtime/orchestration_store.db` — not tracked in Git).
4. Bind delegated identity with **synthetic Bearer fixtures**, transport metadata where propagated, and a **runtime-signed delegation assertion** (HMAC via `NOVA_A2A_DELEGATION_SIGNING_KEY`); never trust caller-supplied employee identifiers or unsigned message fields alone.
5. Route MCP tool execution through **M16 stdio** from the Endpoint Operations specialist only (A2A-to-MCP path).
6. Reserve Microsoft Copilot Studio, Foundry and Agent 365 native A2A as **reference architecture** (`native_*_a2a_verified: false`).

## Consequences

- Genuine cross-process A2A discovery and task delegation are evidenced locally; not production Entra-integrated agent mesh.
- Custom headers may not propagate through all A2A SDK transports; the signed delegation assertion is the fail-closed local boundary. Transport metadata may only reinforce, not override, verified assertions.
- Synthetic signing keys are ephemeral/runtime-supplied; production would bind to Entra workload identity and central key management.
- `GovernedA2ARequestHandler` enforces signed **task-access assertions** on JSON-RPC `GetTask` and `CancelTask`; delegated identity uses **fixture keys** in signed payloads (not bearer tokens).
- Approved business execution from specialists routes through **M13 `WorkflowExecutionService`** when persisting service-request effects.
- Scenario F demonstrates star-topology delegation from the coordinator; specialist onward delegation is denied by policy.

## Alternatives considered

| Alternative | Trade-off |
| --- | --- |
| Custom Python dispatcher only | Does not satisfy genuine protocol execution requirement |
| Fixed catalogue ports only | CI/test collisions; runtime dynamic ports with allowlist preferred |
| In-memory task state only | Fails restart recovery requirement |

## References

- [ADR-010](ADR-010-mcp-rest-and-a2a.md)
- [ADR-026](ADR-026-governed-mcp-rest-integration.md)
- [A2A orchestration architecture](../../multi-agent/a2a-orchestration-architecture.md)