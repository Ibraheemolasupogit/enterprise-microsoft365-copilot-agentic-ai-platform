# ADR-031: Secure enterprise CI/CD and platform ALM

**Status:** Accepted (M21)
**Date:** 2026-11-28
**Related:** ADR-005, ADR-029, ADR-030

## Context

NOVA requires a governed software delivery path for the Microsoft 365-centred transformation platform spanning Power Platform, Copilot Studio agents, declarative agents, Dynamics 365, Salesforce interoperability, MCP/REST/A2A interfaces and local extension packages. M19 and M20 introduced security and evaluation gates; M21 must integrate them into CI/CD without inventing parallel approval engines or claiming remote execution without evidence.

## Decision

1. Extend the existing GitHub Actions workflow with **separated jobs** for repository integrity, software regression and delivery gates (M19/M20/M21), avoiding duplicate full milestone module execution where `validate-repo.sh` already covers local validation.
2. Introduce **`platform_alm`** for release manifests, environment contracts, promotion policy, interface compatibility checks and independent gate results **A–G**.
3. Preserve **M2 Copilot gate failure (26 blockers)** and **native production deployment blocked** as independent outcomes.
4. Use **synthetic environment identifiers** only; production contracts **fail closed** without native deployment evidence.
5. Power Platform artefacts remain **reference descriptors** until PAC CLI validation is authorised.

## Consequences

- Local software release readiness is distinct from production deployment authorisation.
- GitHub-hosted CI is defined in workflow YAML but not claimed as executed until a remote repository run is evidenced.
- Cryptographic signing, SBOM attestation and GitHub OIDC federation are recorded as planned, not implemented.

## Alternatives considered

- Third-party CI platform parallel to GitHub — rejected (duplicates M1 investment).
- Single monolithic CI job rerunning all milestone modules — rejected (M21 gap assessment).