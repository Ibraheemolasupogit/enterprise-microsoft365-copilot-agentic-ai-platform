# Copilot Studio security and ALM (Operations Concierge)

**Milestone:** M12
**Status:** reference architecture

## Agent authentication

- **User identity:** Microsoft Entra ID delegated user for Teams or web channels.
- **Connection identity:** Per-user invoker connections for Graph and custom connectors; dedicated service principals only where batch read is approved and documented.
- **Distinction:** Chat user ≠ connector runtime identity. Authorization revalidates the requester on every tool phase.

## Connector permissions

| Connector (design) | Least privilege |
| --- | --- |
| Microsoft Graph (Intune read) | `DeviceManagementManagedDevices.Read.All` (delegated) for helpdesk; self-scoped reads for employees |
| Custom knowledge bridge | Read-only; no write scopes |
| Dataverse (M13) | Row-level security by business unit |
| Dynamics 365 Case (M14) | Case create only after approval binding |

## DLP and environment boundaries

- Apply Power Platform DLP policies blocking unapproved connectors in production.
- Separate **development**, **test** and **production** environments; no cross-environment connection references.
- Preserve M9 deployment denial until M2 Copilot gate passes.

## Solutions, connection references and environment variables

| ALM element | M12 status |
| --- | --- |
| Managed solution | design-only |
| Connection references | documented in `authentication-model.json` |
| Environment variables | placeholder names only (no tenant values) |
| Solution export/import | **not executed** in M12 |

## Publication gates

1. Structural reference validation (`CopilotStudioReferenceValidator`)
2. M9 `CopilotRolloutAuthorization` (still **deny**)
3. Security review of mutating tools and approval flows
4. Human escalation path tested in non-production
5. Licensing review (Copilot Studio messages and premium connectors) — **assumed**, not purchased in M12

## Human escalation

Escalation topics route to `QUEUE-SYN-DESKTOP` with M14 case stub emission in local simulation. Live queue integration is **planned** for M14.

## Licensing and consumption

Design assumes Copilot Studio capacity and standard Microsoft 365 identity. No live consumption metrics are recorded in this repository.

## Honesty boundary

This document describes **ALM reference design**. It does not represent a executed Copilot Studio solution import, publication or tenant mutation.