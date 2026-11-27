# Foundry specialist extension architecture (M18)

**Status:** implemented (local deterministic provider)
**Milestone:** M18

## Integration with M17

Foundry specialist synthesis is invoked **after** orchestration and tool evidence collection. M17 remains the sole multi-agent orchestration engine.

```mermaid
flowchart LR
  Ops[Operations Concierge / Coordinator]
  A2A[A2A specialists]
  MCP[M16 MCP tools]
  Foundry[Foundry specialist service]
  Ops --> A2A
  A2A --> MCP
  A2A --> Foundry
  M11[M11 knowledge retrieval] --> Foundry
```

## Controls

- Typed contracts in `extensions/foundry/contracts.py`
- Versioned instructions in `extensions/data/system_instructions/`
- Model allowlist via `extensions/foundry/governance.py`
- Structured output validation and grounding requirements
- Deterministic provider (`synthetic_reasoning: true`)
- Disabled Azure adapter in `extensions/foundry/providers/azure_reference.py`

## Reference configuration

See `extensions/reference/foundry_specialist.reference.json` (`native_foundry_execution_verified: false`).