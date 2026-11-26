# Microsoft 365 Copilot Capability and Licensing (NOVA)

**Status:** reference architecture / design-only
**Milestone:** M9
**Evidence:** `copilot/output/capability_entitlement_assessment.json`

---

## Purpose

Document how NOVA distinguishes Copilot-related capabilities and consumption models without asserting prices or live entitlements. Product claims align with [Microsoft 365 Copilot documentation](https://learn.microsoft.com/en-us/copilot/microsoft-365/) themes.

## Capability layers

| Capability | Programme status | Notes |
| --- | --- | --- |
| Microsoft 365 Copilot Chat | reference architecture | Not licensed seat Copilot |
| Licensed Microsoft 365 Copilot | design-only | Blocked while M2 gate fails |
| Declarative agents | planned | WAVE-3 (M11) |
| Copilot Studio agents | design-only | WAVE-4+ |
| Custom-engine agents | blocked | ADR-006 deferral |

## Licensing assumptions

- Base Microsoft 365 eligibility is determined from M4 `licence_assignments` (`copilot_eligible` flag).
- Copilot add-on procurement is **not authorised** in M9.
- Agent consumption (Studio messages, custom runtime) is tracked separately in TCO illustrations.

## Technical prerequisites (summary)

1. M2 readiness gate passed (currently **failed**).
2. Entra Conditional Access and MFA alignment (M6).
3. Intune compliance for pilot devices (M7).
4. SharePoint oversharing remediation (M8).
5. Purview classification and DLP coverage (M8).
6. Human approval and agent ownership (M19 future).

## Limitations

- No live tenant Copilot activation in this milestone.
- Chat experiences must not be mistaken for governed licensed Copilot rollout.