# Scenario B walkthrough — clinical laptop failure

**Status:** implemented (linked milestone demonstration)
**Classification:** Primary **business** portfolio demonstration
**Honesty label:** **Linked milestone executions** — not one continuous native end-to-end run

---

## Business narrative

A clinical support officer reports a laptop failure on a device used for care administration workflows. NOVA must verify identity, assess endpoint compliance (**68%** estate baseline), retrieve permission-aware guidance, open a governed service request, obtain human approval for mutations, execute tools through MCP or REST, persist workflow state, process the case in Dynamics-style operations (stock path A or procurement path B), optionally synchronise partner records, and close the case with audit evidence.

---

## Pathways

| Path | Trigger | Outcome |
| --- | --- | --- |
| A — Stock available | Battery stock `INV-SYN-BATTERY-07` | Reservation and faster repair |
| B — Procurement required | Motherboard `INV-SYN-MOTHERBOARD-07` unavailable | Requisition and finance approval |

Both paths are evidenced separately in M14 outputs.

---

## Participating components (by milestone)

| Step | Milestone | Module | Nature |
| --- | --- | --- | --- |
| Identity / authorisation | M6 | `entra/` | simulated |
| Endpoint assessment | M7 | `intune/scenarios/scenario_b.py` | simulated |
| Policy knowledge (optional) | M11 | Scenario C engine | local retrieval |
| Concierge intake | M12 | `copilot/operations_concierge/scenario_b.py` | local orchestration |
| Workflow persistence | M13 | `power_platform/scenario_b.py` | SQLite authority |
| D365 operations | M14 | `dynamics365/scenario_b.py` | local executable |
| Partner sync | M15 | `salesforce/scenario_b.py` | simulation |
| MCP tool execution | M16 | `integration/scenario_b.py` | MCP stdio + REST |

---

## Sequence (logical — cross-milestone)

```mermaid
sequenceDiagram
  participant User as Clinical officer
  participant Entra as Entra simulator
  participant Intune as Intune simulator
  participant Concierge as Operations Concierge
  participant WF as Workflow M13
  participant Approve as Human approval
  participant D365 as Dynamics local
  participant MCP as MCP tools
  participant SF as Salesforce local

  User->>Entra: Sign-in and role check
  Entra-->>User: Authorised
  User->>Intune: Report device fault
  Intune-->>Concierge: Compliance context
  Concierge->>WF: Create service request
  WF->>Approve: Mutation approval
  Approve-->>WF: Bound approval
  Concierge->>MCP: Tool call when required
  MCP-->>Concierge: Tool result
  Concierge->>D365: Case / work order
  alt Path A
    D365-->>Concierge: Stock reserved
  else Path B
    D365-->>Concierge: Procurement raised
  end
  D365->>SF: Optional partner sync
  Concierge-->>User: Resolution summary
```

---

## Commands (evidence mode)

Run from repository root with `PYTHONPATH=.` where noted:

```bash
python3 -m intune
python3 -m copilot
python3 -m power_platform
python3 -m dynamics365
python3 -m salesforce
PYTHONPATH=. python3 -m integration
```

Or use `./scripts/portfolio-demo.sh evidence` for a bounded chain.

---

## Evidence artefacts

| Artefact | Path |
| --- | --- |
| Endpoint | [intune/output/scenario_b_endpoint_evidence.json](../../intune/output/scenario_b_endpoint_evidence.json) |
| Concierge | [copilot/output/scenario_b_operations_concierge.json](../../copilot/output/scenario_b_operations_concierge.json) |
| Workflow | [power_platform/output/scenario_b_power_platform_workflow.json](../../power_platform/output/scenario_b_power_platform_workflow.json) |
| Dynamics | [dynamics365/output/scenario_b_dynamics365_operations.json](../../dynamics365/output/scenario_b_dynamics365_operations.json) |
| Salesforce | [salesforce/output/scenario_b_salesforce_interoperability.json](../../salesforce/output/scenario_b_salesforce_interoperability.json) |
| MCP | [integration/output/scenario_b_mcp_integration.json](../../integration/output/scenario_b_mcp_integration.json) |

---

## Idempotency and transaction integrity

M13 and M16 tests cover duplicate prevention and approval-parameter binding. Review `tests/test_m16_correction.py` and M13 workflow outputs for correlation identifiers linking M7/M12/M13 evidence.

---

## What this is not

- Not a single Copilot Studio published bot talking to live Dataverse and Dynamics online in one session.
- Not proof that SLA (**74%**) or procurement cycle (**21 days**) baselines improved.
- Not authorised Copilot or pilot rollout (M2 gate failed; M23 denies pilot authorisation).
