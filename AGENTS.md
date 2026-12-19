# AGENTS.md — Persistent Engineering Instructions

These instructions apply to every human contributor and every AI coding agent working in this repository. They take precedence over convenience when they conflict with a shortcut.

---

## Mission

Build a coherent **Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform** for the fictional organisation **NOVA Healthcare Services**. Microsoft 365 is the architectural centre. Treat the programme as one enterprise transformation, not a set of isolated labs.

---

## Non-negotiable constraints

1. **Milestone discipline** — Implement only the milestone explicitly in scope. Do not prematurely build later milestones.
2. **No real data** — Never introduce real patient, clinician, employee, tenant identifier or production credential data. Use synthetic data only (see `docs/governance/synthetic-data-policy.md`).
3. **No unapproved cloud spend** — Do not deploy cloud resources, purchase licences or mutate a live tenant unless the task explicitly authorises it and records evidence of approval.
4. **No fabricated evidence** — Do not invent deployment results, test pass rates, adoption metrics or business benefits. Mark unknowns as planned, design-only, simulated or blocked.
5. **Honest status labels** — Use only: `implemented`, `tested`, `simulated`, `reference architecture`, `design-only`, `planned`, `blocked`.
6. **British English** — All documentation uses British English spelling and phrasing.
7. **Independent design** — Draw on authoritative concepts; do not reproduce proprietary courseware, exam questions or copyrighted training text. Validate product claims against official Microsoft documentation.
8. **No remote or commit without authorisation** — Do not create a remote GitHub repository, commit or push unless the user explicitly requests it.
9. **Security first** — Never commit secrets, tokens, certificates or connection strings. Follow `SECURITY.md` and `docs/governance/security-policy.md`.
10. **Avoid empty scaffolding** — Do not create hundreds of empty directories or placeholder files for future milestones.

---

## Working principles

### Architecture

- Prefer Microsoft 365-native capabilities before introducing parallel platforms.
- Record significant choices as Architecture Decision Records under `docs/architecture/decisions/`.
- Preserve trade-offs and business justification in ADRs and charter documents.
- Prefer least privilege, Zero Trust and Purview-aligned data handling in every design.

### Documentation

- Update the implementation status and evidence registers when capability state changes.
- Link related artefacts rather than duplicating large sections.
- Keep diagrams (Mermaid preferred) in sync with narrative architecture.
- Follow `docs/standards/documentation-standards.md`.

### Code and automation

- Prefer PowerShell, Microsoft Graph, Bicep/Terraform (when authorised), and official SDKs over ad-hoc scripts.
- Keep scripts idempotent and safe by default (what-if / dry-run where available).
- Add validation checks for repository integrity before claiming milestone completion.
- Follow `docs/standards/engineering-standards.md`.

### Agentic AI work (future milestones)

- Separate knowledge grounding, tool use, orchestration, evaluation and human approval.
- Treat agents as governed enterprise workloads, not demos.
- Design for observability, auditability and kill-switch / disable controls from the outset of agent milestones.

---

## Milestone context (current)

**Current milestone:** M28B — Live Azure deployment evidence consolidation (complete — documentation only; S2 teardown verified; auth defect open)
**Next milestone:** M29 — Cloud authentication remediation (planned — no live deploy without explicit authorisation)

The original **M1–M24** programme completion point (portfolio assurance at M24) is preserved. M25+ extends cloud lifecycle design; it does not authorise spend or native deployment without explicit human approval.

When asked to continue the programme, default to the next incomplete milestone unless the user specifies otherwise. Always STOP when the requested milestone is complete unless further work is authorised.

---

## Repository map for agents

| Need | Location |
| --- | --- |
| Programme overview | `README.md` |
| Organisation context | `docs/organisation/nova-healthcare-profile.md` |
| Charter and scope | `docs/charter/` |
| Architecture | `docs/architecture/` |
| Status and evidence | `docs/governance/implementation-status.md`, `docs/governance/evidence-register.md` |
| Risks and policies | `docs/governance/` |
| Validation | `scripts/validate-repo.sh` |

---

## Required completion ritual (every milestone)

1. Implement only in-scope artefacts.
2. Run `./scripts/validate-repo.sh` (and any milestone-specific checks).
3. Update implementation status and evidence registers honestly.
4. Review consistency, security and architectural coherence; fix deficiencies.
5. Report: completion status, files created/changed, ADRs, validation results, risks, git status summary, proposed commit message, readiness for the next milestone.
6. Do **not** commit or push unless explicitly authorised.

### Milestone report metadata (mandatory in final agent report)

Record execution metadata **separately** from deterministic programme evidence (synthetic dataset timestamps, assessment manifests, scenario JSON fixtures).

| Field | Rule |
| --- | --- |
| Start timestamp (UTC) | From the operating system at milestone work start; if not captured at start, state **not recorded** — do not invent. |
| Completion timestamp (UTC) | From the operating system when reporting; use `date -u` or equivalent. |
| Elapsed execution time | Compute only when both start and completion UTC timestamps were captured; otherwise state **not computed**. |
| Model used | Agent model name if the environment exposes it; otherwise **not available**. |
| Usage consumption | Token or billing metrics only when the environment exposes them; otherwise **not available**. |
| Validation results | Actual command output summaries (`unittest`, `validate-repo.sh`, whitespace checks). |
| Git baseline | Branch name, cleanliness, and diff scope at report time (no fabricated commit hashes). |
| Commit status | Whether a commit or push occurred and whether the user authorised it. |

Never replace or alter fixed synthetic evidence timestamps (for example M4 `generated_at` or manifest checksums) with live execution timestamps.

---

## Refusal guidance for AI agents

Refuse or escalate if a request would:

- Exfiltrate or invent production credentials.
- Use or generate realistic patient-identifiable information presented as real.
- Deploy or configure production tenants without explicit approval.
- Skip status honesty or fabricate evidence.
- Reproduce proprietary Microsoft exam or MCT course content verbatim.
