# Contributing

Thank you for contributing to the NOVA Healthcare Microsoft 365 Copilot & Agentic AI Transformation Platform portfolio.

## Before you start

1. Read [AGENTS.md](AGENTS.md) — persistent engineering constraints.
2. Read the [transformation charter](docs/charter/transformation-charter.md) and [scope boundaries](docs/charter/scope-and-boundaries.md).
3. Confirm which milestone is in scope. Do not implement future milestones opportunistically.
4. Review [security](SECURITY.md) and [synthetic data](docs/governance/synthetic-data-policy.md) policies.

## Contribution types

| Type | Expectation |
| --- | --- |
| Documentation | British English, linked to status/evidence registers where status changes |
| Architecture decisions | New ADR with context, decision, consequences and alternatives |
| Automation / code | Safe defaults, no secrets, validation coverage where practical |
| Evidence | Real artefacts only; label simulated vs tested clearly |

## Workflow

1. Create a feature branch from `main` (when version control commits are authorised).
2. Make focused changes aligned to a single milestone or ADR.
3. Run repository validation:

   ```bash
   ./scripts/validate-repo.sh
   ```

4. Update `docs/governance/implementation-status.md` and `docs/governance/evidence-register.md` if capability state changed.
5. Open a pull request with a clear summary of *why* the change exists and how it was validated.

## Coding and documentation standards

- [Documentation standards](docs/standards/documentation-standards.md)
- [Engineering standards](docs/standards/engineering-standards.md)

## What we will reject

- Commits containing secrets, real PHI/PII, or production tenant identifiers.
- Fabricated test results or business-value claims.
- Large empty directory trees for unstarted milestones.
- Unscoped changes that pull forward later roadmap items without charter update.
- Verbatim proprietary training or examination content.

## Commit messages

Use concise, imperative subject lines focused on intent, for example:

```text
Add Milestone 1 transformation charter and repository foundation
```

## Questions

Raise design questions as ADRs or documented risks rather than informal chat-only decisions when the outcome affects architecture, security or scope.
