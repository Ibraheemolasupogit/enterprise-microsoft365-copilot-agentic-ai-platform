# Security Policy (Programme Detail)

**Status:** implemented (policy artefact)  
**Applies to:** All milestones  
**Companion:** [SECURITY.md](../../SECURITY.md)  
**Last updated:** 2026-11-24

---

## 1. Objectives

Protect the confidentiality, integrity and availability of NOVA’s (synthetic) digital workplace designs, future non-production tenants, agent toolchains and repository contents. Prevent real-world harm from leaked secrets or inappropriate healthcare data handling examples.

---

## 2. Security design principles

1. **Zero Trust orientation** — Never trust network location alone; verify explicitly, use least privilege, assume breach.
2. **Microsoft 365-aligned controls** — Prefer Entra ID, Conditional Access, Intune compliance, Purview and Defender capabilities over bespoke parallel controls where suitable.
3. **Secure by default scripts** — Automation defaults to read-only / what-if; mutating actions require explicit flags and logging.
4. **Agent tool mediation** — Mutating tools sit behind policy checks and human approval for high impact (see logical architecture).
5. **Defence in depth** — Identity, device, data, application and monitoring controls reinforce each other.

---

## 3. Repository security controls (current)

| Control | Implementation |
| --- | --- |
| Secret exclusion | `.gitignore` patterns for env files, keys, certs |
| Contribution policy | `CONTRIBUTING.md` rejects secret-bearing commits |
| Reporting process | `SECURITY.md` |
| Validation | `scripts/validate-repo.sh` checks for required security artefacts and basic forbidden patterns |
| Least privilege CI | GitHub Actions `contents: read` by default |

---

## 4. Identity and access (forward design)

| Topic | Direction |
| --- | --- |
| Human admin access | PIM-eligible roles; no standing global admin for daily work |
| Workload identity | Managed identities / app registrations with minimal Graph scopes |
| Agent identities | Distinct app identities per agent domain where practical; no shared god-tokens |
| Break-glass | Documented emergency accounts excluded from day-to-day automation |

Detailed baselines belong to Milestone 6+.

---

## 5. Data security

- Classification via Purview labelling patterns (Milestone 8+).
- Copilot grounding limited to approved sites/libraries (Milestone 9+).
- Synthetic data only (ADR-003).
- No production data exports into git history.

---

## 6. Prohibited activities

- Storing real patient data, even “temporarily”.
- Embedding client secrets in workflow YAML.
- Disabling security validation to “make CI green”.
- Granting agents unbounded Graph `Directory.ReadWrite.All`-style permissions without ADR and IG review.

---

## 7. Incident response (repository)

1. Revoke exposed credentials immediately.
2. Remove secrets from git history if committed (authorised maintainer action).
3. Record the incident in the evidence/risk registers with factual timeline.
4. Adjust `.gitignore` / validation patterns to prevent recurrence.

---

## 8. Policy ownership

| Role | Responsibility |
| --- | --- |
| Enterprise Architect | Policy coherence with ADRs |
| Security Analyst persona | Control patterning for Defender/Entra |
| IG Lead persona | Data handling alignment |
| Contributors | Day-to-day adherence |
