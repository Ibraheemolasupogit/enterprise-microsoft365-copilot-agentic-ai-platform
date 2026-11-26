# Trust Boundaries (M6)

**Status:** reference architecture · simulated enforcement only

```mermaid
flowchart TB
  subgraph authorisation["Human / guest sign-in"]
    U[User context]
    CA[Conditional Access simulator]
    U --> CA
  end
  subgraph workloads["Automation boundary"]
  SP[Service principal]
    MI[Managed identity]
    AG[Agent runtime]
  end
  subgraph data["Immutable synthetic SOR"]
    M4[M4 canonical dataset]
    M6F[M6 overlay fixtures]
  end
  subgraph mutable["Isolated simulation (gitignored)"]
    ES[entra/simulation/lifecycle_state.json]
    MS[m365/simulation/simulation_state.json]
  end
  CA -->|read| M4
  CA -->|read| M6F
  AG -->|authorize| SP
  AG -->|authorize| MI
  workloads -->|never writes| M4
  workloads --> ES
```

## Boundaries

| Boundary | Inside | Outside / blocked |
| --- | --- | --- |
| B1 — Dataset integrity | Read M4 canonical JSON | Write or patch M4 from M6 |
| B2 — Tenant truth | Local simulators and fixtures | Live Entra / Graph enforcement |
| B3 — Agent privilege | Explicit run-as identity + scoped tool allow-list | Unrestricted creator privilege inheritance |
| B4 — Lifecycle execution | `EntraSimulationState` audit records | Production account disable or licence mutation |
| B5 — Copilot gate | M2 assessment unchanged | Claiming simulated CA remediates Copilot blockers |

Emergency access (`CA-EMERG-001` / `ENTRA-SYN-EMERGENCY-001`) is modelled in policy JSON with explicit break-glass conditions only — not enabled in live tenants from this repository.