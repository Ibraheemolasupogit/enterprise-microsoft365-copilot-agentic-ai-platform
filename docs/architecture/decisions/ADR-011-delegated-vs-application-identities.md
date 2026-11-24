# ADR-011 — Delegated versus Application Identities

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

M2 shows standing privileged roles, 12 high-privilege apps estimated, no secret monitoring, and unassessed workload identities (CTL-IAM-05).

## Decision

1. **Delegated (user) context** for Copilot and admin actions attributable to a person.
2. **Application identities** for unattended agents and integrations with **least-privilege** Graph/API scopes, prefer **managed identities** where platform supports.
3. No shared multi-purpose application identity across unrelated agents.
4. Certificate-based auth preferred over secrets; secret rotation monitored.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Application-only automation | Weak attribution; audit gaps |
| User embedded service accounts | Violates least privilege patterns |

## Security, cost, limitations

- Security: Conditional Access and PIM apply to humans; app roles reviewed per agent.
- Cost: operational overhead for identity lifecycle.
- Limitation: Some legacy connectors may still require secrets short-term.

## Revisit when

- Workload identity assessment (REM-COV-IAM-05) completes, or Microsoft Entra agent identity guidance updates.