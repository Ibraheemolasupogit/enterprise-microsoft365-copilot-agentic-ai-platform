# Documentation Standards

**Status:** implemented  
**Related ADR:** [ADR-004](../architecture/decisions/ADR-004-british-english-and-documentation-system.md)  
**Last updated:** 2026-11-24

---

## Language

- Use **British English** in all narrative documentation.
- Retain official product names and UI strings as published by vendors.
- Prefer plain, precise language over marketing fluff.
- Expand acronyms on first use in each document.

## Structure

Every substantive document should include:

1. Title
2. Status label (from the approved vocabulary)
3. Last updated date
4. Purpose or context
5. Body sections with clear headings
6. Links to related ADRs or registers where relevant

## Status vocabulary

Use only: `implemented`, `tested`, `simulated`, `reference architecture`, `design-only`, `planned`, `blocked`.

## Diagrams

- Prefer **Mermaid** in markdown for architecture, sequence and flow diagrams.
- Keep diagrams focused; split large views rather than creating unreadably dense charts.
- Ensure diagram labels match capability IDs or component names used in prose.

## Cross-referencing

- Link to files using repository-relative paths.
- Do not duplicate entire ADRs inside other docs; summarise and link.
- When status changes, update `implementation-status.md` and `evidence-register.md` in the same change set when practical.

## Formatting

- Markdown tables for registers and comparisons.
- Fenced code blocks for commands and tree views.
- Avoid committing binary documents when markdown suffices.
- Do not embed secrets in examples; use placeholders such as `<CLIENT_SECRET>`.

## Naming

| Artefact | Convention |
| --- | --- |
| ADRs | `ADR-NNN-kebab-title.md` |
| Evidence IDs | `EV-YYYYMMDD-##` |
| Risk IDs | `R-##` |
| Capability IDs | `C##` |

## Review checklist

- [ ] British English spelling checked
- [ ] Status label present and honest
- [ ] No real PHI/PII or secrets
- [ ] Links resolve
- [ ] Diagrams render (Mermaid syntax sanity)
- [ ] Related registers updated if needed
