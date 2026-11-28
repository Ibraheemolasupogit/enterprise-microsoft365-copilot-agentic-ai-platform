# Scenario F walkthrough — multi-agent enterprise operations

**Status:** implemented
**Classification:** Primary **agentic AI engineering** demonstration
**Protocols:** Actual local **A2A HTTP JSON-RPC** and **MCP stdio**
**Reasoning:** Deterministic fixture providers — not a live multi-model LLM farm

---

## Business narrative

Following a clinical laptop failure, a coordinator agent orchestrates specialist agents for endpoint assessment, knowledge retrieval, security review, procurement preparation and Dynamics-aligned operations. The user receives an evidence-grounded aggregated response. Partial specialist failure and human escalation paths are modelled.

---

## Architecture roles

| Role | Implementation |
| --- | --- |
| Coordinator | `multi_agent/coordinator.py` |
| Specialists | Endpoint, knowledge, security, procurement, D365 ops agents |
| A2A transport | HTTP JSON-RPC on loopback ports |
| Tool plane | MCP stdio (`integration/mcp_server.py`) |
| Extension (optional) | M18 Foundry fixture for specialist synthesis |

See [a2a-orchestration-architecture.md](../multi-agent/a2a-orchestration-architecture.md).

---

## Execution flow

```mermaid
sequenceDiagram
  participant User as Operator
  participant Coord as Coordinator
  participant A2A as A2A HTTP transport
  participant Spec as Specialist agent
  participant MCP as MCP stdio server
  participant Agg as Response aggregator

  User->>Coord: Multi-agent task
  Coord->>A2A: Delegate subtask
  A2A->>Spec: JSON-RPC call
  Spec->>MCP: Tool invocation
  MCP-->>Spec: Structured tool result
  Spec-->>A2A: Specialist payload
  A2A-->>Coord: Delegation result
  Coord->>Agg: Merge with grounding checks
  Agg-->>User: Final output + evidence refs
```

---

## Security and delegation concepts

| Concept | Behaviour in portfolio |
| --- | --- |
| Tool invocation vs delegation | Tools via MCP; subtasks via A2A |
| Delegated identity | Specialist runs under allowlisted agent identity |
| Signed assertions | Delegation signing lifecycle (ephemeral test keys) |
| Replay protection | Correlation and nonce patterns in M17 tests |
| Task ownership | Coordinator retains accountability |
| Retry policy | Bounded read retries; mutation reconciliation (M16/M17) |
| Partial failure | Tolerated below threshold; documented in output JSON |
| Human escalation | Escalation flags when policy requires approver |

Disclaimer in evidence: `Scenario F uses genuine local A2A JSON-RPC delegation; business effects remain simulated.`

---

## Command

```bash
PYTHONPATH=. python3 -m multi_agent
```

Optional extension synthesis:

```bash
PYTHONPATH=. python3 -m extensions
```

---

## Primary evidence

[multi_agent/output/scenario_f_multi_agent_operations.json](../../multi_agent/output/scenario_f_multi_agent_operations.json)

Extension trace: [extensions/output/scenario_f_specialist_intelligence_extension.json](../../extensions/output/scenario_f_specialist_intelligence_extension.json)

---

## Protocol verification

Dependency pins: [integration/requirements-mcp.txt](../../integration/requirements-mcp.txt), [multi_agent/requirements-a2a.txt](../../multi_agent/requirements-a2a.txt). Tests: `tests/test_m17_a2a.py`, `tests/test_m16_mcp.py`.

`native_*_a2a_verified` flags in output must be read literally — local SDK execution is evidenced; native Entra agent mesh is not.

---

## Limitations

- No live Copilot Studio agent mesh or Foundry deployment.
- LLM responses are **deterministic fixtures** where providers are fixture-based.
- Does not demonstrate improvement to maturity **1.15/5** or reduction of **26** Copilot blockers.
