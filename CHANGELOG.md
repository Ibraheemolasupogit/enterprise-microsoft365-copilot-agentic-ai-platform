# Changelog

All notable changes to this programme repository are recorded in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) principles. Status labels follow the repository vocabulary defined in `README.md`.

## [Unreleased]

### Planned

- Milestone 4 — Synthetic Healthcare Enterprise

## [0.3.0] — 2026-11-24

### Added

- Milestone 3 target enterprise architecture, environment boundaries, remediation plan narrative, and gated adoption strategy.
- Machine-readable remediation, adoption wave, and architecture component mappings.
- ADR-006 through ADR-014 on Copilot, agents, integration, identity and simulation.
- M3 traceability engine (`assessment.engine.traceability`) and unit tests.

### Status notes

- M2 Copilot readiness gate remains **failed**; remediations are planned with `remediated: false`.
- No cloud deployment or tenant changes.

## [0.2.0] — 2026-11-24

### Added

- Milestone 2 synthetic Microsoft 365 estate inventories, maturity model, Copilot readiness gaps, business processes and value baseline.
- Dependency-minimal Python assessment engine that validates inputs, scores maturity, classifies gaps and writes a deterministic report.
- Unit tests for invalid records, duplicate identifiers, missing evidence, scoring, severity, readiness gates, determinism and baseline metrics.
- Current-state assessment narrative at `docs/assessment/current-state-assessment.md`.

### Status notes

- Assessment evidence class is **assumed_synthetic**. Overall maturity score 1.15. Copilot readiness gate failed.
- No live tenant connection, cloud deployment or claimed business benefit.

## [0.1.0] — 2026-11-24

### Added

- Repository foundation for Milestone 1 (Repository Foundation and Transformation Charter).
- Portfolio `README.md`, `AGENTS.md`, contribution and security policies.
- NOVA Healthcare organisation profile and enterprise transformation charter.
- Business problem statement, transformation objectives, scope and architectural boundaries.
- Initial enterprise capability map and high-level logical architecture (Mermaid).
- Context source register and initial architecture decision records (ADR-001 to ADR-005).
- Implementation status register, evidence register and risk register.
- Documentation standards, engineering standards, security and synthetic-data policies.
- Basic GitHub Actions CI workflow and executable `scripts/validate-repo.sh` checks.

### Status notes

- Milestone 1 artefacts are **design-only** / **implemented** as documentation and repository tooling.
- No cloud resources deployed; no licences purchased; no live tenant changes.
- No deployment or business-value evidence claimed.
