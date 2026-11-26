# Employee Onboarding Sequence (Scenario A)

```mermaid
sequenceDiagram
  participant HR as HR (synthetic)
  participant WF as OnboardingWorkflow
  participant LIC as LicenceDecisionEngine
  participant G as GraphClient (mock)
  participant SIM as SimulationState

  HR->>WF: Approved request (AAR-SYN-ONBOARD-001)
  WF->>WF: Validate site/department/persona
  WF->>LIC: Assess licence eligibility
  LIC-->>WF: SKU + copilot blocked (M2 gate)
  WF->>G: Validate groups / members (read)
  WF-->>HR: OnboardingPlan (dry-run)
  Note over WF,SIM: execute_simulated only if no errors
  WF->>SIM: Record provision evidence (idempotent)
```

Privileged Entra roles are **rejected** during standard onboarding. Copilot seats are **never** assigned in M5.