# Curated evidence snapshots versus runtime artefacts

**Status:** implemented (repository policy)

---

## Policy

Committed `*/output/*.json` files are **sanitised evidence snapshots** for portfolio, assurance and gate milestones (M19 `security_assurance/output/`, M21 `platform_alm/output/`, M22+ operations outputs, M24 portfolio catalogue). They are regenerated locally by module entry points but **intentionally versioned** so reviewers can diff stable artefacts without live tenants.

**Exceptions:**

| Location | Tracked in Git | Rationale |
| --- | --- | --- |
| `portfolio_assurance/output/claims_to_evidence_matrix.json` | Yes | Machine-readable claims trace (EV-20261128-03) |
| `portfolio_assurance/output/evidence_catalogue.json` | Yes | Capability index (EV-20261128-02) |
| `portfolio_assurance/output/portfolio_assurance_gate.json` | Yes | M24 gate outcome (EV-20261128-01) |
| `portfolio_assurance/runtime/` | No | Mutable runtime (if present) |
| Other JSON under `portfolio_assurance/output/` | No | Must not be committed without policy review |

`scripts/validate-repo.sh` enforces exactly these three tracked portfolio JSON files.

---

## Root cause note (corrective audit)

M24 introduced committed portfolio outputs **and** a validator that rejected any tracked `portfolio_assurance/output/*.json`. That contradicted M19/M21 practice and broke validation after the milestone commit. The validator now aligns with this policy.

---

## Reproduction

```bash
PYTHONPATH=. python3 -m portfolio_assurance
./scripts/validate-repo.sh
```

Compare regenerated files with committed snapshots; commit updates only when gate semantics or catalogue content intentionally changes.