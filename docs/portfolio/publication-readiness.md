# Intellectual property and publication readiness

**Status:** implemented (assessment)
**Repository visibility:** Unchanged by M24 — no push or publish performed by this milestone alone

---

## Suitability checklist

| Check | Status |
| --- | --- |
| NOVA Healthcare explicitly fictional | Yes — [organisation profile](../organisation/nova-healthcare-profile.md) |
| Enterprise data synthetic only | Yes — [synthetic data policy](../governance/synthetic-data-policy.md) |
| No real NHS patient/employee records | Yes — enforced by ADR-003 |
| No proprietary Microsoft course deck reproduction | Yes — independent design; [context source register](../governance/context-source-register.md) |
| No certification exam banks | Yes — AGENTS.md refusal rules |
| No restricted lab source copies | Yes |
| Official Microsoft docs referenced appropriately | Yes — product claims should cite learn.microsoft.com |
| Third-party dependencies documented | Partial — see module requirements files; no full SBOM lock |
| Original implementation distinguished from patterns | Yes — ADRs and classification matrix |

---

## Licence status

Inspect repository root `LICENSE` if present. **Do not** silently impose a new open-source licence without repository owner decision. If absent, document that publication requires explicit licence selection.

---

## Prohibited implications

- Microsoft endorsement of the project
- Live NHS operational relationship
- Verified CI badges without remote run evidence
- Production Copilot or tenant deployment authorisation

---

## Pre-publication security

| Check | Status |
| --- | --- |
| Gitleaks baseline classified (17 findings) | Yes — [publication-security-audit.md](publication-security-audit.md) |
| Historical fingerprint exceptions only | Yes — root `.gitleaksignore` (17 verified entries) |
| Active CI signing material ephemeral | Yes — `scripts/provision_ephemeral_delegation_signing_key.py` |
| Predictable signing literals in active workflow/tests | Removed (historical commits unchanged) |
| M24 portfolio output tracking policy | Yes — [curated-evidence-snapshots.md](curated-evidence-snapshots.md) |
| Personal email in Git history | **Exposed** — rewrite not performed |
| Dependency vulnerability scan | **Partial** — `pip-audit` 2.10.1 clean on MCP/A2A pins (2026-11-28); no CI lockfile or full SBOM |
| MCP SDK pin | `mcp==1.30.0` — see [publication-security-audit.md](publication-security-audit.md) |

---

## Safe publication practices

1. Run this checklist and [publication-security-audit.md](publication-security-audit.md) before external sharing.
2. Scrub logs for fixture tokens if capturing terminal output.
3. Use [claims-to-evidence-matrix.md](claims-to-evidence-matrix.md) for any numeric slide.
4. Prefer linking to this repository over exporting unversioned PDFs alone.
5. Re-run Gitleaks 8.30.x after any change; do not extend `.gitleaksignore` without classification.

---

## ADR-034 alignment

M24 gate pass authorises **local portfolio acceptance** only — not public release without separate human authorisation ([ADR-034](../architecture/decisions/ADR-034-final-portfolio-consolidation.md)).
