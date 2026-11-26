# Policy knowledge agent (M11)

**Milestone:** M11
**Agent ID:** `AGENT-SYN-KNOWLEDGE`
**Status:** implemented (local simulation) · live deployment **blocked**

## Objective

Governed **NOVA Policy Knowledge Assistant** targeting Microsoft 365 **declarative agent** packaging, with executable local validation and permission-aware retrieval distinct from native Copilot knowledge search.

## Components

| Component | Path |
| --- | --- |
| Declarative package | `copilot/agent_package/nova-policy-knowledge/` |
| Local retrieval engine | `copilot/knowledge_agent/retrieval.py` |
| Grounded response builder | `copilot/knowledge_agent/response.py` |
| Scenario C | `copilot/knowledge_agent/scenario_c.py` |
| Evaluation benchmark | `copilot/knowledge_agent/evaluation.py` |
| Corpus index | `copilot/data/knowledge_corpus_index.json` |
| M4 supplements | `copilot/data/knowledge_supplements.json` |

## Knowledge corpus

- **M4 canonical** knowledge documents DOC-SYN-0001–0006 (governed library) mapped to onboarding, IT support, information security, device management, procurement and information governance.
- **Supplement** `SUP-POL-REMOTE-001` covers remote working; outdated `SUP-POL-ONBOARD-DRAFT` supports version-conflict tests.
- M4 `canonical_dataset.json` is **not modified**; checksum regression tests apply.

## Authorization model

Retrieval composes:

1. Entra persona and **RBAC** (`entra/rbac/matrix.py`)
2. Purview **classification, DLP and sharing** (`purview/engine.py`)
3. M10 **Copilot grounding** flag and prompt-injection detection (`copilot/workplace/grounding.py`)

Protected content is filtered before citations or summaries are produced. Local behaviour is labelled `local_retrieval_only: true` in outputs.

## Scenario C (PROC-POLICY)

End-to-end flow: employee question → identity validation → authorised retrieval → grounded response stub → citations → Purview audit sample.

Run:

```bash
python3 -m copilot
```

Output: `copilot/output/scenario_c_policy_knowledge.json`

## Evaluation

Deterministic cases in `copilot/data/knowledge_evaluation_dataset.json`. Report: `copilot/output/knowledge_agent_evaluation_report.json`. Results are **not** generative model evaluation.

## Package validation honesty

Local validator (`copilot/knowledge_agent/manifest.py`) performs **structural** checks only (required files, required fields, read-only actions). It does **not** download or apply official Microsoft JSON Schemas.

| Check | M11 evidence |
| --- | --- |
| Structural validation | `structural_validation_passed: true` when required artefacts present |
| Official JSON Schema | `official_json_schema_validated: false` — run Agents Toolkit / jsonschema against URLs in manifest `$schema` fields |
| Declarative agent | References `https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.0/schema.json`; manifest `version`: **v1.0** |
| Teams manifest | References `https://developer.microsoft.com/json-schemas/teams/v1.19/MicrosoftTeams.schema.json`; `manifestVersion`: **1.19** |

## Helpdesk SharePoint scope

`sharepoint.read.site_member` on **ROLE-HELPDESK** is mapped only to `RES-SHAREPOINT-IG` (governed knowledge site). It does **not** grant tenant-wide SharePoint access. Document retrieval still requires policy-domain allowlist (`it_support`, `device_management`), Purview clearance/DLP, copilot grounding flags and item-level permissions simulation.

## Deployment

See [declarative-agent-deployment-runbook.md](declarative-agent-deployment-runbook.md). Live deployment remains denied while the M2 Copilot gate fails.

## Related ADR

[ADR-021](../architecture/decisions/ADR-021-declarative-knowledge-agent.md)