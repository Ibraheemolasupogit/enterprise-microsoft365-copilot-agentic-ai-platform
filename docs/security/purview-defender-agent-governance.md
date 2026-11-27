# Purview, Defender and Agent 365 governance mapping (M19)

**Status:** reference architecture + simulated local patterns — **not** live tenant configuration

| Governance intent | Local simulation | Native Microsoft target (unverified) |
| --- | --- | --- |
| Sensitivity labels | `purview/engine.py` label clearance | Purview sensitivity labels |
| DLP | Simulated block on guest sharing | Purview DLP policies |
| Retention | Documented in M8 artefacts | Microsoft 365 retention |
| External sharing | Guest denial in knowledge retrieval | SharePoint sharing policies |
| Restricted knowledge | `authorised_for_copilot_grounding` flags | Copilot knowledge boundaries |
| Agent activity audit | M19 audit contract + SQLite stores | Purview audit / Agent 365 activity |
| Incident escalation | Scenario E containment approval | Defender XDR automated response |
| Approved model usage | M18 model catalogue | Azure AI model inventory |
| Agent inventory | `multi_agent/data/agent_registry.json` | Copilot Studio / Agent 365 registry |

**UK healthcare considerations (design-only):** administrative synthetic data only; clinical boundary respected (no EPR write); DPIA and residency assessments remain planned in charter — not evidenced as completed accreditation.