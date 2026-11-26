"""Microsoft Graph Intune endpoint catalogue (verify paths on Microsoft Learn)."""

from __future__ import annotations

from dataclasses import dataclass

from m365.graph.contracts import GraphEndpoint


@dataclass(frozen=True)
class IntuneGraphRequest:
    endpoint_key: str
    method: str = "GET"
    path_params: dict[str, str] | None = None
    query: dict[str, str] | None = None


# v1.0 device management paths (representative; beta flagged where noted).
INTUNE_ENDPOINTS: dict[str, GraphEndpoint] = {
    "managed_devices": GraphEndpoint(
        "/deviceManagement/managedDevices",
        "List Intune managed devices",
        ("DeviceManagementManagedDevices.Read.All",),
        ("DeviceManagementManagedDevices.Read.All",),
    ),
    "managed_device": GraphEndpoint(
        "/deviceManagement/managedDevices/{id}",
        "Single managed device",
        ("DeviceManagementManagedDevices.Read.All",),
        ("DeviceManagementManagedDevices.Read.All",),
    ),
    "device_compliance_policies": GraphEndpoint(
        "/deviceManagement/deviceCompliancePolicies",
        "Compliance policies",
        ("DeviceManagementConfiguration.Read.All",),
        ("DeviceManagementConfiguration.Read.All",),
    ),
    "device_configurations": GraphEndpoint(
        "/deviceManagement/deviceConfigurations",
        "Configuration profiles",
        ("DeviceManagementConfiguration.Read.All",),
        ("DeviceManagementConfiguration.Read.All",),
    ),
    "device_compliance_policy_states": GraphEndpoint(
        "/deviceManagement/managedDevices/{id}/deviceCompliancePolicyStates",
        "Per-device compliance policy state",
        ("DeviceManagementManagedDevices.Read.All",),
        ("DeviceManagementManagedDevices.Read.All",),
    ),
    "mobile_apps": GraphEndpoint(
        "/deviceAppManagement/mobileApps",
        "Mobile apps inventory",
        ("DeviceManagementApps.Read.All",),
        ("DeviceManagementApps.Read.All",),
    ),
    "managed_app_policies": GraphEndpoint(
        "/deviceAppManagement/managedAppPolicies",
        "App protection policies",
        ("DeviceManagementApps.Read.All",),
        ("DeviceManagementApps.Read.All",),
        beta=True,
    ),
}