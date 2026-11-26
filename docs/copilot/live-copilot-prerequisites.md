# Live Copilot Prerequisites (NOVA)

**Status:** design-only / blocked
**Last reviewed:** 2026-11-26

---

## Deployment gate

| Check | Expected | Current (synthetic) |
| --- | --- | --- |
| M2 maturity | 1.15 preserved | 1.15 |
| Copilot blockers | 26 | 26 |
| Gate passed | true to roll out | **false** |
| M4 checksum | immutable | unchanged |

## Integration evidence

| Domain | Source | Live ready? |
| --- | --- | --- |
| Identity / CA | M6 Entra engine | simulated |
| Endpoints | M7 Intune compliance | simulated |
| Oversharing | M8 SharePoint assessment | findings open |
| Purview DLP | M8 Purview engine | findings open |
| Defender posture | M8 correlation | simulated |
| Licensing | M5 + M4 dataset | no Copilot seats assigned |

## Authorisation code path

`copilot/authorization.py` denies rollout unless gate passes, blocker count matches, maturity unchanged, human approval recorded, and no unauthorised licence assignment request.

## Next steps (M12+)

M11 declarative knowledge agent package passes **local structural checks** only (`docs/copilot/policy-knowledge-agent.md`); official Microsoft JSON Schema validation is not performed in-repo. Live agent deployment and Copilot workloads remain blocked until this checklist shows **passed** with evidence — not before.