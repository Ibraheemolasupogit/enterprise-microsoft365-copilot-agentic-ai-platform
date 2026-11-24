# ADR-008 — Indexed Knowledge versus Real-Time Retrieval

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

M2 knowledge quality is poor (GAP-09). Copilot grounding over the whole tenant is unsafe due to oversharing.

## Decision

1. **Primary grounding:** indexed, governed SharePoint libraries and approved connectors (authoritative policy centres).
2. **Real-time retrieval (Graph/search APIs, Fabric Data Agent)** only for defined freshness scenarios with the same permission model and explicit scope lists.
3. Entire tenant-wide indexing is out of scope until sharing and labels mature.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Tenant-wide index first | Faster demo; unacceptable IG risk |
| Manual copy only | Safe but no AI value |

## Security, cost, limitations

- Security: indexed scope must match label/DLP policy.
- Cost: curation labour in WAVE-0/3; Fabric queries add capacity cost later.
- Limitation: stale content must be retired via content lifecycle.

## Revisit when

- Label coverage and sharing metrics from remediation evidence exceed pilot thresholds, or regulatory guidance changes grounding requirements.