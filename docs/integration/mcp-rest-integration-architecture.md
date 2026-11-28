# MCP and REST integration architecture (M16)

**Status:** implemented (local executable MCP stdio and REST loopback) · cloud native connectors **reference architecture**

## Architectural centre

Microsoft 365 remains the collaboration and identity hub. **MCP** exposes governed tools to agent hosts (Copilot Studio, Foundry, Operations Concierge). **REST** serves application and Power Platform custom connector integration. **Power Platform connectors** continue workflow integration into Dataverse (M13). **A2A** agent delegation is reserved for M17.

```mermaid
flowchart TB
  subgraph agents [Agent surfaces]
    M365Copilot[Microsoft 365 Copilot]
    Studio[Copilot Studio]
    Foundry[Microsoft Foundry]
    OpsConcierge[Operations Concierge]
  end
  subgraph transport [Transport adapters M16]
    MCP[MCP stdio server]
    REST[REST v1 API]
  end
  subgraph services [Shared business services M4-M15]
    Ops[Operations Concierge tools]
    D365[Dynamics 365 store]
    SF[Salesforce store]
    M11[M11 knowledge retrieval]
    PP[M13 workflows]
  end
  Studio --> MCP
  Foundry --> MCP
  OpsConcierge --> MCP
  PP --> REST
  MCP --> Ops
  REST --> Ops
  Ops --> D365
  Ops --> SF
  Ops --> M11
  Ops --> PP
```

## When to use MCP versus REST

| Pattern | Prefer |
| --- | --- |
| Agent tool discovery and typed invocation | MCP |
| Power Automate / custom connector | REST + OpenAPI |
| First-party Microsoft APIs with documented Graph contracts | Microsoft Graph / native connectors (M5, M15 boundaries) |
| Long-lived service-to-service automation | REST with OAuth client credentials (design in M16, not live) |

MCP tool `readOnlyHint` annotations are **not** security enforcement — authorization is executable in `EnterpriseOperationsService` and underlying M6/M12/M15 engines.

## Authentication

Local execution uses synthetic Bearer fixtures (`integration/data/auth_fixtures.json`). Production requires Microsoft Entra ID tokens, on-behalf-of for MCP hosts, and correlation identifiers propagated to audit logs.

## Protocol evidence

- **SDK:** `mcp==1.30.0` (pinned in `integration/requirements-mcp.txt`; M16 milestone gate executed with `1.28.1`)
- **Protocol revision (SDK default negotiation):** `2025-11-25` supported family documented in `integration/data/protocol_metadata.json`
- **Local transport:** stdio (verified in automated tests)
- **Streamable HTTP:** reference only (`integration/reference/streamable_http.reference.md`)

## Tool catalogue

Twelve enterprise tools are defined in `integration/data/enterprise_tool_catalogue.json`, each with typed input schema, mutation classification, approval requirements and owning business service.

## Honesty boundaries

| Capability | M16 status |
| --- | --- |
| Local MCP initialize / list_tools / call_tool | **tested** |
| Local REST endpoints | **tested** |
| Copilot Studio MCP publication | reference architecture |
| Foundry native tool host | reference architecture |
| Entra OAuth | design-only |
| A2A | planned M17 |