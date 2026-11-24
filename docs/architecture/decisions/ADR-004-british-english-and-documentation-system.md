# ADR-004 — British English and Documentation System

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

NOVA Healthcare Services is framed as a UK NHS-style organisation. Contributors and AI agents may default to US English or inconsistent document layouts, harming professionalism and searchability.

## Decision

1. All narrative documentation uses **British English** (prefer “organisation”, “centred”, “modernisation”, “artefact”, “licence” as noun, “defence”, etc.).
2. Product names retain official Microsoft spelling (e.g. Microsoft Defender, Favorites if UI-bound — product UI strings excepted).
3. Documentation lives primarily under `docs/` with stable paths referenced from `README.md`.
4. Mermaid is the preferred diagram format for version-controllable architecture views.
5. Material decisions use ADRs under `docs/architecture/decisions/`.

## Consequences

- Editorial pass required on AI-generated drafts for US spellings.
- Diagrams remain reviewable in pull requests without binary files.
- Some US-centric Microsoft docs quotes may appear in references; surrounding commentary stays British English.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| US English for alignment with Microsoft docs | Conflicts with UK organisation framing |
| Free-form wiki without ADR discipline | Weak architectural memory |

## References

- [Documentation standards](../../standards/documentation-standards.md)
