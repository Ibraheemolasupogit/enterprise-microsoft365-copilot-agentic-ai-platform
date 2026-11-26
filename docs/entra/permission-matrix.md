# Entra RBAC and Permission Matrix (Simulated)

**Machine-readable matrix:** `entra/data/role_permission_matrix.json`

## Design principles

- **Least privilege** — default deny; explicit allow per role-action pair.
- **Separation of duties** — privileged directory roles rejected during standard onboarding (`onboarding: true`).
- **No standing global admin** — simulated administrators require PIM activation metadata.
- **Application vs delegated** — service principals cannot request scopes outside their registered grants.

## PIM simulation

`entra/rbac/pim.py` models:

- Eligibility records per identity and role
- Time-bound activation with expiry and approval flags
- Deny on expired or unapproved activation (`PIM_ACTIVATION_EXPIRED`)

This is **not** Microsoft Entra Privileged Identity Management.

## Agent execution

| Check | Outcome when violated |
| --- | --- |
| Unknown agent ID | Deny |
| Disabled on-behalf-of user | Deny |
| Action exceeds SP registered scopes | Deny |
| Cross-user resource access without alignment | Deny |

See `entra/authorization/agent.py` and security scenarios `SEC-06`–`SEC-08`.

## M11 knowledge retrieval (Helpdesk SharePoint read)

`sharepoint.read.site_member` on **Helpdesk Operator** is constrained to resource `RES-SHAREPOINT-IG` via `action_resource_map` (governed knowledge site — not tenant-wide). M11 adds a **policy-domain allowlist** (`it_support`, `device_management` only) in `copilot/data/knowledge_corpus_index.json`. Purview clearance, DLP, grounding flags and item permissions are still evaluated in `PolicyKnowledgeRetrieval` before any source metadata enters the response builder.