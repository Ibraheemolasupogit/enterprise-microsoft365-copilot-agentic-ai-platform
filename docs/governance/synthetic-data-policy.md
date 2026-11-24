# Synthetic Data Policy

**Status:** implemented (policy artefact)  
**Related ADR:** [ADR-003](../architecture/decisions/ADR-003-synthetic-data-only.md)  
**Last updated:** 2026-11-24

---

## 1. Policy statement

All people, patients, organisations, locations, clinical anecdotes and operational metrics used in this repository **must be synthetic** (fictional) unless they are public product names (e.g. Microsoft Teams) or clearly marked public-domain references.

NOVA Healthcare Services itself is fictional.

---

## 2. Allowed data

| Category | Examples | Labelling requirement |
| --- | --- | --- |
| Synthetic staff personas | P-NUR-01 Ward Sister | Document as synthetic |
| Synthetic sites | “NOVA Riverside Hospital (fictional)” | Include fictional marker |
| Synthetic patients | Generated names/IDs in M4 datasets | Header/metadata: `synthetic: true` |
| Synthetic tickets / cases | Operations concierge examples | Fictional narrative |
| Aggregated illustrative metrics | “~8,500 staff” | Stated as illustrative |

---

## 3. Forbidden data

- Real NHS patient records or extracts
- Real staff HR data, payroll, home addresses, or personal phone numbers
- Real authentication secrets, tenant IDs from production with credentials, or certificate private keys
- Scraped personal data from social media or public leaks
- Screenshots containing live production mailbox content with real people

---

## 4. Identification rules for synthetic IDs

Preferred patterns for future datasets (Milestone 4+):

| Entity | Pattern example |
| --- | --- |
| Staff | `STAFF-SYN-#####` |
| Patient | `PAT-SYN-#####` |
| Site | `SITE-SYN-##` |
| Case | `CASE-SYN-#####` |

Avoid mimicking valid NHS number checksums in a way that could be mistaken for real identifiers in operational systems. Prefer obviously synthetic formats.

---

## 5. AI generation guidance

When using AI tools to create sample data:

1. Instruct the model that all records are fictional.
2. Ban use of the user’s real colleagues or patients as templates.
3. Review outputs for accidental real phone numbers, emails or addresses.
4. Mark files with a YAML or markdown header stating synthetic status.

---

## 6. Enforcement

- Peer review for data-bearing pull requests.
- Validation script may expand heuristics over time (for example, flagging PEM private-key headers).
- Violations require removal, history remediation if needed, and risk register update.

---

## 7. Milestone 4 readiness

This policy is a prerequisite for **Milestone 4 — Synthetic Healthcare Enterprise**. Dataset schemas and generators must reference this document.
