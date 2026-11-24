# Context Source Register

**Status:** implemented (register artefact)  
**Last updated:** 2026-11-24  
**Purpose:** Record authoritative inputs that inform programme design, and the rules for using them.

---

## Usage rules

1. **Independent design** — Implementations in this repository are originally authored for NOVA Healthcare Services.
2. **No proprietary reproduction** — Do not copy MCT lab steps, examination questions, or copyrighted courseware text into the repository.
3. **Validate product claims** — Before asserting a product capability in implementation milestones, confirm against **official Microsoft documentation** current at the time of build.
4. **Concept ≠ content** — Course codes below indicate thematic coverage only.

---

## Thematic sources (non-exhaustive)

| Source ID | Source | Themes used (high level) | Allowed use | Prohibited use |
| --- | --- | --- | --- | --- |
| SRC-01 | Dynamics 365 Healthcare Operations & Agentic AI architecture concepts | Healthcare operations patterns, agentic assistance around service/field processes | Independent architecture patterns | Copying vendor workshop IP verbatim |
| SRC-02 | AB-620 integrated agent engineering concepts | Agent engineering lifecycle ideas | Design vocabulary, governance thinking | Exam dumps / lab reproduction |
| SRC-03 | AB-100 Agentic AI Business Solutions Architect concepts | Business solution architecture for agentic AI | Capability mapping, solution structuring | Proprietary assessment content |
| SRC-04 | MD-102 themes | Endpoint management / Intune-oriented administration | M7 design inputs | Course lab copy |
| SRC-05 | MD-4011 themes | Modern endpoint / related Microsoft training themes | Endpoint posture inputs | Course lab copy |
| SRC-06 | MS-102 themes | Microsoft 365 administrator capabilities | M5 tenant admin patterns | Course lab copy |
| SRC-07 | MS-4002 themes | Copilot / AI in Microsoft 365 oriented topics | Copilot readiness framing | Course lab copy |
| SRC-08 | MS-4004 themes | Copilot-related productivity / enablement themes | M9–M10 scenario design | Course lab copy |
| SRC-09 | MS-4014 themes | Agent / Copilot Studio oriented concepts | M12 design inputs | Course lab copy |
| SRC-10 | MS-4017 themes | Agent building / extension themes | Agents SDK / custom agent inputs | Course lab copy |
| SRC-11 | MS-4018 themes | Advanced agent / orchestration themes | M16–M17 design inputs | Course lab copy |
| SRC-12 | MS-4019 themes | Governance / responsible AI oriented themes | M19–M20 controls | Course lab copy |
| SRC-13 | MS-4021 themes | Business solutions / Power Platform adjacent themes | M13–M14 inputs | Course lab copy |
| SRC-14 | MS-4022 themes | Integration / extensibility themes | MCP/REST/integration inputs | Course lab copy |
| SRC-15 | MS-4023 themes | Adoption / value / operating model themes | M22–M23 inputs | Course lab copy |
| SRC-16 | Official Microsoft Learn / product docs | Product-accurate behaviour | Primary validation source for implementations | N/A — preferred citation target |

Course code themes are indicative. Exact module mapping is intentionally not reproduced.

---

## Citation practice for later milestones

When an implementation depends on a product feature:

```text
Claim: <capability>
Validated against: <Microsoft Learn / Docs URL>
Accessed: <YYYY-MM-DD>
Status: implemented | design-only | ...
```

Store citations in the evidence register or adjacent README for that component.

---

## Register maintenance

Update this register when a new major conceptual source is adopted, or when a source is retired because product direction changed.
