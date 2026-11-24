# Engineering Standards

**Status:** implemented  
**Last updated:** 2026-11-24  
**Related:** [AGENTS.md](../../AGENTS.md), [ADR-005](../architecture/decisions/ADR-005-milestone-scoped-delivery.md)

---

## Goals

Keep the repository lean, secure, milestone-scoped and operable by both human engineers and AI coding agents.

---

## General rules

1. **Milestone scope** — Build only what the current milestone requires.
2. **No empty sprawl** — Do not create placeholder trees for future work.
3. **Small, reviewable changes** — Prefer focused diffs with clear intent.
4. **Safe defaults** — Scripts default to non-destructive behaviour.
5. **No secrets in git** — Use examples and secret stores (later milestones).
6. **Depend carefully** — Avoid unnecessary packages and frameworks.

---

## Languages and tools (expected over the programme)

| Area | Preferred approach |
| --- | --- |
| Documentation | Markdown + Mermaid |
| M365 automation | PowerShell + Microsoft Graph |
| Infra as code (when authorised) | Bicep or Terraform with review |
| Agents | Copilot Studio, declarative agents, official Agents SDK |
| Power Platform ALM | PAC CLI / solution-based ALM (M21) |
| CI | GitHub Actions |

Milestone 1 only requires shell validation and GitHub Actions YAML.

---

## Script standards

- Place executable checks under `scripts/`.
- Use `set -euo pipefail` for bash scripts.
- Print clear PASS/FAIL output.
- Exit non-zero on failure (CI must fail closed).
- Document usage in the script header comment.

---

## CI standards

- Default `permissions: contents: read`.
- Pin action major versions thoughtfully; review before upgrading.
- Run repository validation on pull requests and pushes to `main` when remote exists.
- Do not publish artefacts containing secrets.

---

## Code comment and naming hygiene (future code)

- Prefer self-explanatory names over narrating comments.
- Comment *why* for non-obvious security or compliance choices.
- Use British English in user-facing messages where we control the copy.

---

## Definition of done (engineering change)

1. Fulfils an in-scope milestone requirement or fixes a defect.
2. Passes `./scripts/validate-repo.sh`.
3. Updates status/evidence registers when capability state changes.
4. Introduces or updates ADR when a material decision is made.
5. Contains no secrets or real sensitive data.

---

## Explicit non-goals for engineering process

- Perfect future-proof monorepo layout on day one.
- Deploying cloud resources from CI without approval gates.
- Treating green CI as proof of tenant security.
