# Prompt catalogue (M10)

**Status:** simulated
**Source of truth:** `copilot/data/prompt_catalogue.json`
**Manifest:** `copilot/output/prompt_catalogue_manifest.json`

Six versioned templates cover Outlook, Teams, Word, Excel, PowerPoint and Copilot Chat. Each template records:

- Business objective and persona
- Input and output contracts
- Permitted knowledge sources and security restrictions
- Human-review requirements and evaluation metric IDs
- Version and ownership metadata (`ownership_persona_id`: P-ARC-01)

Templates are **not** deployed to Microsoft 365 Copilot prompt libraries in M10. They define the programme’s governance contract for future pilot configuration (M11+).

See [workplace-productivity-scenarios.md](workplace-productivity-scenarios.md) for execution context.