# Workplace Copilot productivity scenarios

**Milestone:** M10
**Status:** simulated
**Related:** [evaluation-framework.md](evaluation-framework.md), [pilot-charter.md](pilot-charter.md), [ADR-020](../architecture/decisions/ADR-020-governed-workplace-productivity.md)

## Purpose

Provide governed, reusable Microsoft 365 workplace productivity scenarios for NOVA Healthcare using synthetic content and M4 canonical records. Outputs are **draft-only**; live Microsoft 365 Copilot is **not executed** while the M2 readiness gate remains failed.

## Capability coverage

| Area | Use case ID | Engine entry point |
| --- | --- | --- |
| Outlook | UC-OUTLOOK-INBOX | `WorkplaceScenarioEngine.outlook_inbox_workflow` |
| Teams | UC-TEAMS-MEETING | `WorkplaceScenarioEngine.teams_meeting_workflow` |
| Word | UC-WORD-POLICY | `WorkplaceScenarioEngine.word_policy_workflow` |
| Excel | UC-EXCEL-OPS | `WorkplaceScenarioEngine.excel_operations_workflow` |
| PowerPoint | UC-PPT-BOARD | `WorkplaceScenarioEngine.powerpoint_briefing_workflow` |
| Copilot Chat | UC-KNOWLEDGE-DISCOVERY | `WorkplaceScenarioEngine.copilot_chat_discovery` |

Synthetic inputs live in `copilot/data/workplace_fixtures.json`. Prompt templates are versioned in `copilot/data/prompt_catalogue.json`.

## Scenario D — executive productivity

End-to-end flow (`ExecutiveProductivityScenarioD`):

1. Ingest synthetic Teams transcript and Excel operational context.
2. Compute KPIs via `ExecutiveKpiCalculator` (deterministic).
3. Draft executive briefing with source references and missing-evidence flags.
4. Build PowerPoint outline linked to KPI bullets.
5. Require human review and approval before publication.

Evidence: `copilot/output/scenario_d_executive_productivity.json`, `copilot/output/executive_kpi_report.json`.

## Architecture (simulation)

```mermaid
flowchart LR
  M4[M4 canonical dataset] --> KPI[Executive KPI calculator]
  FIX[Workplace fixtures] --> ENG[Workplace scenario engine]
  M4 --> GRD[Knowledge grounding]
  PUR[Purview engine] --> GRD
  ENG --> GRD
  KPI --> SCEN[Scenario D]
  ENG --> SCEN
  SCEN --> PUB[Publication authorisation]
  SCEN --> OUT[JSON evidence]
```

## Security and responsible AI

- Grounding denies documents with `authorised_for_copilot_grounding: false`.
- Prompt-injection patterns in source content block grounding.
- `WorkplacePublicationAuthorization` denies send, publish and transaction approval without human steps.
- Entra `AuthorizationService` denies excessive agent retrieval (see `workplace_security_audit.json`).

## Evaluation

`WorkplaceEvaluationEngine` reuses the M9 `evaluation_contract.json` baseline tasks. Benchmark scores are **simulated**; `realised_roai` is **null**. Do not cite processing times as measured productivity savings.

## Licensing and live prerequisites

Copilot add-on licences and live workload APIs remain **blocked** per [live-copilot-prerequisites.md](live-copilot-prerequisites.md). M10 does not assign licences or call cloud Copilot endpoints.

## Local execution

```bash
python3 -m copilot
```

Writes M9 and M10 artefacts under `copilot/output/`. Regression tests: `tests/test_workplace_copilot.py`.

## Trade-offs

| Choice | Benefit | Cost |
| --- | --- | --- |
| Deterministic KPI engine | Auditable numbers | No spreadsheet formula parsing |
| Fixture-driven narratives | Stable CI | Less linguistic variety |
| Draft-only publication | Safety | No end-user preview in M365 clients |