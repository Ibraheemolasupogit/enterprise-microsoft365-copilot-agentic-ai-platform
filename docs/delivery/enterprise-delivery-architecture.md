# Enterprise delivery architecture

Microsoft 365 remains the architectural centre. Delivery spans **local deterministic simulation**, **GitHub CI verification** and **native Microsoft platform ALM** (design/reference until authorised).

```mermaid
flowchart LR
  subgraph local [Local engineering]
    SRC[Git source]
    VAL[validate-repo.sh]
    M19[M19 security gate]
    M20[M20 evaluation gate]
    M21[platform_alm]
  end
  subgraph github [GitHub CI - defined not evidenced by default]
    CI_A[Integrity job]
    CI_B[Regression job]
    CI_C[Delivery gates job]
  end
  subgraph native [Native Microsoft platforms]
    PP[Power Platform ALM]
    M365A[M365 declarative agent]
    D365[Dynamics 365]
    SF[Salesforce boundary]
  end
  SRC --> VAL --> M19 --> M20 --> M21
  SRC -.-> CI_A --> CI_B --> CI_C
  M21 -. planned promotion .-> PP
  M21 -. planned promotion .-> M365A
```

See also `docs/delivery/environment-topology.md`, `docs/delivery/promotion-policy.md` and ADR-031.