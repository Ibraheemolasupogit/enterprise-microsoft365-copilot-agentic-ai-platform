# Extension decision framework (M18)

**Status:** implemented (documentation + NOVA scenario application)
**Milestone:** M18

Microsoft 365 remains the employee experience and identity hub. Use this framework before building custom extensions.

## Capability options

| Option | When to prefer | When to avoid |
| --- | --- | --- |
| Microsoft 365 Copilot | Productivity workloads inside M365 apps | Deep transactional orchestration without human checkpoints |
| Declarative agents | Knowledge-grounded Q&A with curated content | Complex multi-step operational reasoning |
| Copilot Studio agents | Governed business processes, tool use, approvals | Specialist model control or bespoke analytical engines |
| Foundry specialist agents | Complex synthesis, custom reasoning pipelines, regulated prompts | Simple FAQ or workflow already suited to Studio |
| Fabric data agents | Governed metrics over enterprise semantic models | Ad-hoc SQL or unmanaged spreadsheets |
| Custom-engine agents (SDK) | Branded experiences, Teams/M365 entry points | Capabilities already met by Copilot Studio |
| Custom web applications | Composite UX over REST/MCP/A2A boundaries | Replacing M365 as collaboration hub |
| REST / MCP / A2A integrations | Tool invocation and specialist delegation | Re-implementing identity or approval engines |

## Evaluation dimensions

Assess each candidate against: business process complexity; reasoning depth; grounding requirements; structured versus unstructured data; security/compliance; latency; model control; extensibility; licensing/consumption; operational ownership; engineering effort; data residency; build versus buy.

## NOVA Healthcare scenario application

| Scenario | Recommendation | Rationale |
| --- | --- | --- |
| Clinical employee laptop failure (Scenario F) | Copilot Studio coordinator + A2A specialists + MCP tools | Existing M12/M16/M17 path; Foundry synthesises evidence only |
| Executive operational briefing (Scenario D) | M365 workplace workflows + Fabric-style analytics + Foundry synthesis | KPIs from canonical data; missing measurements remain absent |
| Partner coordination (Scenario G) | Dynamics system of record + Salesforce interoperability | ADR-012 boundary preserved |
| Helpdesk operational analytics | Fabric data agent pattern (allowlisted) | Prevents unrestricted SQL |
| Future branded portal | Microsoft 365 Agents SDK reference + local HTTP substitute | Publication not verified in local milestone |

## Honesty labels

| Label | Meaning in this repository |
| --- | --- |
| Executed local implementation | Python modules and tests run on the developer machine |
| Validated local integration | Cross-milestone paths exercised (e.g. A2A + analytical query) |
| Native platform reference configuration | JSON/markdown reference artefacts only |
| Unverified native platform integration | Explicit `*_verified: false` flags |

## Licensing and cost (synthetic assumptions)

Illustrative catalogue pricing is stored in `extensions/data/model_catalogue.json`. Values are **not** actual consumption charges. Fabric capacity and Foundry model hosting require separate approval per ADR-007 and charter scope.