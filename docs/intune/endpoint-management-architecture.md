# Endpoint Management Architecture (M7)

**Status:** implemented · simulated
**Organisation:** NOVA Healthcare Services (synthetic)

## Purpose

Provide a mock-backed Intune and endpoint management layer that inventories M4 devices, evaluates compliance policies, simulates lifecycle transitions and feeds compliance signals into the M6 Conditional Access simulator.

## Logical view

```mermaid
flowchart LR
  M4[(M4 canonical devices)]
  OVL[intune/data overlays]
  SIM[intune/simulation state]
  INV[Device inventory catalogue]
  CMP[Compliance engine]
  LCY[Lifecycle workflow]
  GPH[Mock Graph Intune provider]
  CA[M6 Conditional Access]
  M4 --> INV
  OVL --> INV
  SIM --> INV
  INV --> CMP
  INV --> GPH
  CMP --> LCY
  INV --> CA
  LCY --> SIM
```

## Design rules

- M4 `canonical_dataset.json` is never written by M7 code paths.
- Stale or missing compliance evidence yields `unknown` and fail-closed access decisions.
- Compliance policy outcomes take precedence over `unknown` when both apply.
- Remediation requires helpdesk RBAC and approved troubleshooting context.

## Related artefacts

| Topic | Path |
| --- | --- |
| Policy catalogue | [policy-catalogue.md](policy-catalogue.md) |
| Graph permissions | [graph-permissions-matrix.md](graph-permissions-matrix.md) |
| Remediation workflow | [remediation-workflow.md](remediation-workflow.md) |
| Live prerequisites | [live-intune-prerequisites.md](live-intune-prerequisites.md) |
| Platform trade-offs | [platform-trade-offs.md](platform-trade-offs.md) |