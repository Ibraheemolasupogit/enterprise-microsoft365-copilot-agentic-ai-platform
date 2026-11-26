# Defender XDR Architecture (M8)

**Status:** reference architecture · **Evidence:** simulated

## Scope boundary

| Workload | Responsibility |
| --- | --- |
| Defender XDR | Cross-product correlation, incident lifecycle, analyst assignment |
| Defender for Endpoint | Device risk, isolation recommendations (signals from M7) |
| Defender for Office 365 | Mail and collaboration threats |
| Defender for Identity | Sign-in and identity anomalies |
| Defender for Cloud Apps | SaaS OAuth and session policy |

## Incident flow (Scenario E)

```mermaid
flowchart LR
  A[Security alerts] --> B[Correlation]
  B --> C[Triage]
  C --> D[Read auth]
  D --> E[Evidence collection]
  E --> F[Simulated summary]
  F --> G[Analyst assessment]
  G --> H[Approved containment]
  H --> I[Audit evidence]
```

Containment requires `ROLE-SEC-ANALYST` with human approval and revalidation. Read-only roles cannot authorise state-changing operations.

## Related artefacts

- `defender/correlation/engine.py`
- `defender/scenarios/scenario_e.py`
- `defender/output/scenario_e_security_incident.json`