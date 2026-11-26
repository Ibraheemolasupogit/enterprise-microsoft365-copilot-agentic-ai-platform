# Live Intune Integration Prerequisites

**Status:** design-only · blocked until IG and platform approval

## Before connecting a dev/test tenant

1. Record an ADR amendment and update the evidence register with approver names and dates.
2. Provision an Entra app registration with least-privilege Graph permissions from [graph-permissions-matrix.md](graph-permissions-matrix.md).
3. Confirm M6 Conditional Access export or validation scope — M7 does not replace Entra policy enforcement.
4. Define device pilot cohort and rollback plan; no production clinical devices in first wave.
5. Ensure Purview and Defender milestones (M8) alignment for overlapping controls.

## Explicit non-goals for M7

- No automatic enrolment of NOVA synthetic identities.
- No licence purchase (Intune Plan 1, Suite, Windows 365).
- No representation of simulated compliance as live closure of M2 blockers.

## Evidence expected after live pilot (future)

- Managed device export hash (redacted)
- Compliance policy deployment change record
- Access review for helpdesk remediation roles