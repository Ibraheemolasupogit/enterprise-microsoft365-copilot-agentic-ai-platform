# Microsoft 365 Administration and Graph Architecture (M5)

**Status:** implemented · tested (mock provider)
**Graph API version:** v1.0 (no beta dependencies in this milestone)

```mermaid
flowchart TB
  subgraph Consumers["M5 consumers"]
    INV[Inventory reports]
    ONB[Onboarding workflow]
    LIC[Licence engine]
  end
  subgraph Client["GraphClient"]
    RETRY[Retry / 429]
    PAGE[Pagination]
    AUD[Sanitised audit log]
  end
  subgraph Providers["Providers"]
    MOCK[MockGraphProvider → M4 canonical data]
    LIVE[LiveGraphProvider — disabled by default]
  end
  INV --> Client
  ONB --> Client
  ONB --> LIC
  Client --> MOCK
  Client -.-> LIVE
```

## Boundaries

| Mode | Behaviour |
| --- | --- |
| **mock** (default) | Deterministic responses from `enterprise/output/canonical_dataset.json` |
| **live** | Requires `NOVA_M365_LIVE_ENABLED=true`; **blocks synthetic IDs**; HTTP not implemented in M5 |

State changes for onboarding write only to `m365/simulation/simulation_state.json`, never to the canonical M4 dataset.

## Limitations

Not all M365 admin functions are exposed via Graph. SharePoint/Teams metadata in inventory reports is sourced from M4 digital workplace sections alongside mock Graph directory reads.