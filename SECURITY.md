# Security Policy

## Supported scope

This repository currently contains **design-only foundation artefacts** (Milestone 1). There is no deployed production service. Security expectations still apply to documentation, scripts, CI and any future code.

## Reporting a vulnerability

If you discover a security issue in this repository (for example, accidental secret exposure, unsafe script defaults, or insecure architectural guidance):

1. **Do not** open a public issue that includes secrets or exploit detail.
2. Contact the repository maintainers privately with:
   - Description of the issue
   - Affected files or workflows
   - Potential impact
   - Suggested remediation if known
3. Allow reasonable time for remediation before any public disclosure.

Because this is a portfolio demonstration for a fictional organisation, there is no formal bug-bounty programme.

## Secret handling

- Never commit API keys, client secrets, certificates, connection strings, or `.env` files with values.
- Use `.env.example` (keys only) when environment templates are required.
- Rotate any credential that may have been exposed, even in a fictional tenant context used for demos.
- Prefer Microsoft Entra ID workload identities and managed identities over long-lived secrets in later milestones.

## Data classification

| Class | Examples | Allowed in repo? |
| --- | --- | --- |
| Public design | Architecture diagrams, ADRs, policies | Yes |
| Synthetic enterprise | Fictional patients, sites, staff personas | Yes, if clearly labelled synthetic |
| Confidential real | Real NHS patient data, real employee HR data | **Never** |
| Secrets | Tokens, passwords, certificates | **Never** |

See [synthetic data policy](docs/governance/synthetic-data-policy.md) and [security policy (detailed)](docs/governance/security-policy.md).

## Secure development expectations (forward-looking)

When implementation milestones begin:

- Enforce least privilege on Graph, Power Platform and Azure resources.
- Prefer Conditional Access, Privileged Identity Management and just-in-time access patterns.
- Log and audit agent tool invocations that can mutate systems.
- Require human approval for high-impact agent actions (Milestone 19 design target).
- Treat Copilot grounding sources as governed content subject to Purview controls.

## Dependency and CI security

- Pin GitHub Actions to reputable versions; review workflow permissions (`contents: read` by default).
- Do not grant `write` permissions to workflows unless required and justified in an ADR.
- Fail closed when validation scripts detect forbidden patterns (secrets heuristics, real-data markers).
