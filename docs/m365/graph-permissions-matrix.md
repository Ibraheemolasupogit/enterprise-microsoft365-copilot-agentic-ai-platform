# Graph API and Permissions Matrix

**Source of truth for paths:** [Microsoft Graph REST API v1.0](https://learn.microsoft.com/en-us/graph/api/overview) — validate before live use.

| Operation | Graph v1.0 path | Delegated permission | Application permission | M5 mock |
| --- | --- | --- | --- | --- |
| Organisation | `GET /organization` | `Organization.Read.All` | `Organization.Read.All` | Yes |
| List users | `GET /users` | `User.Read.All` | `User.Read.All` | Yes |
| Get user | `GET /users/{id}` | `User.Read.All` | `User.Read.All` | Yes |
| List groups | `GET /groups` | `Group.Read.All` | `Group.Read.All` | Yes |
| Group members | `GET /groups/{id}/members` | `GroupMember.Read.All` | `GroupMember.Read.All` | Yes |
| Subscribed SKUs | `GET /subscribedSkus` | `Organization.Read.All` | `Organization.Read.All` | Yes |
| Directory roles | `GET /directoryRoles` | `RoleManagement.Read.Directory` | `RoleManagement.Read.Directory` | Yes |
| User licence details | `GET /users/{id}/licenseDetails` | `User.Read.All` | `User.Read.All` | Yes |

**Beta endpoints:** none used in M5.

**Write operations:** not exposed in M5; onboarding execution is simulation-only.