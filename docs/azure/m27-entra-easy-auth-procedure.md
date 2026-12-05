# M27 Entra application registration and Easy Auth procedure

**Status:** design-only (M27A.1)
**Trust model:** single-tenant confidential **web** application (no SPA redirect surface).

## 1. Register the Entra application

1. Sign in to the Microsoft Entra admin centre with authorisation to create app registrations.
2. Create a **Web** application (not single-page application):
   - Name: `NOVA Agent Workload (portfolio demo)`
   - Supported account types: **Accounts in this organisational directory only** (single tenant).
3. Under **Authentication** → **Add a platform** → **Web**:
   - Redirect URI: `https://<container-app-fqdn>/.auth/login/aad/callback`
   - Do **not** enable implicit grant or SPA mobile/desktop flows.
4. Create a **client secret**; store only in ACA secret settings at deploy time (never in Git).
5. Under **App roles**, create application roles (value strings must match `extensions/data/entra_identity_mapping.json`):

| App role display | Value (`entra_role_value`) | Demo persona |
| --- | --- | --- |
| NOVA Employee | `Nova.Employee` | Requester (cannot approve) |
| NOVA Helpdesk | `Nova.Helpdesk` | Independent approver |
| NOVA Executive Operations | `Nova.ExecutiveOps` | Executive dashboard |
| NOVA AI Engineering | `Nova.AIEngineering` | Engineering persona |

6. Assign roles to **distinct** users (or governed groups) before demonstration.

## 2. Separation of duties

- A single principal must **not** hold both `Nova.Employee` and `Nova.Helpdesk` for the live approval demonstration.
- `cloud_auth.py` maps Entra roles to NOVA RBAC; spoofing another employee via `X-NOVA-Initiating-User` is denied in cloud mode.
- Executive and engineering roles are read/execute oriented and cannot approve human operations.

## 3. Live demonstration identity options

| Option | Description | When to use |
| --- | --- | --- |
| **A — Two existing identities** | Two real tenant users: one with `Nova.Employee`, one with `Nova.Helpdesk` | Preferred when available without new objects |
| **B — Temporary least-privilege test user** | Separate short-lived user, Helpdesk role only, removed after M28 | When requester uses daily account but approver must be independent |

If **neither** option can be authorised, the **independent approval** demonstration remains **blocked** (programme honest status).

## 4. Wire Easy Auth on Azure Container Apps (stage 2)

Parameters for `infrastructure/bicep/stage2-application.bicep`:

- `entraTenantId` — directory (tenant) ID
- `entraClientId` — application (client) ID
- `entraClientSecret` — client secret (secure parameter)
- `enableExternalIngress` — `true` only when image digest and secrets validated

Bicep configures:

- `Microsoft.App/containerApps/authConfigs@2024-03-01` with `globalValidation.unauthenticatedClientAction: Return401`
- Health probes on `/healthz` and `/readyz` excluded from login redirect
- `httpSettings.requireHttps: true`
- OpenID issuer: `https://login.microsoftonline.com/{tenantId}/v2.0`

Official reference: [Enable authentication with Microsoft Entra ID in Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/authentication-entra).

## 5. Persona mapping (runtime)

Mapping file: `extensions/data/entra_identity_mapping.json` (synthetic placeholders until live object IDs are recorded in **sanitised** runbooks only — not production credentials).