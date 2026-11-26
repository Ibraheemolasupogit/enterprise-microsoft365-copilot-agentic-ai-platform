# Microsoft Graph — Intune Permissions Matrix (representative)

Verify permission names and API versions on [Microsoft Graph permissions reference](https://learn.microsoft.com/en-us/graph/permissions-reference) and [Intune Graph overview](https://learn.microsoft.com/en-us/graph/api/resources/intune-graph-overview) before any live integration.

| Operation | Graph path (v1.0 unless noted) | Delegated permission | Application permission |
| --- | --- | --- | --- |
| List managed devices | `GET /deviceManagement/managedDevices` | DeviceManagementManagedDevices.Read.All | DeviceManagementManagedDevices.Read.All |
| Read managed device | `GET /deviceManagement/managedDevices/{id}` | DeviceManagementManagedDevices.Read.All | DeviceManagementManagedDevices.Read.All |
| Compliance policies | `GET /deviceManagement/deviceCompliancePolicies` | DeviceManagementConfiguration.Read.All | DeviceManagementConfiguration.Read.All |
| Configuration profiles | `GET /deviceManagement/deviceConfigurations` | DeviceManagementConfiguration.Read.All | DeviceManagementConfiguration.Read.All |
| Per-device compliance state | `GET /deviceManagement/managedDevices/{id}/deviceCompliancePolicyStates` | DeviceManagementManagedDevices.Read.All | DeviceManagementManagedDevices.Read.All |
| Mobile apps | `GET /deviceAppManagement/mobileApps` | DeviceManagementApps.Read.All | DeviceManagementApps.Read.All |
| App protection (beta) | `GET /deviceAppManagement/managedAppPolicies` | DeviceManagementApps.Read.All | DeviceManagementApps.Read.All |

**M7 scope:** read-only mock handlers in `intune/graph/mock_provider.py`. Mutating operations (enrol, retire, sync) are **planned** for a future live milestone.

**M6 alignment:** read-only inventory uses `device.read.all` (`ROLE-ENDPOINT-READER`). Simulated remediation requires `device.remediate.compliance` plus approved troubleshooting; retire/reassign use `device.manage.lifecycle` on helpdesk — not read-only scopes.