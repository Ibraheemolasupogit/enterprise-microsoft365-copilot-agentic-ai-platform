"""Mock Graph Intune provider — read-only over NOVA inventory catalogue."""

from __future__ import annotations

import uuid
from typing import Any

from intune.graph.contracts import INTUNE_ENDPOINTS
from intune.inventory.catalogue import DeviceInventoryCatalogue
from m365.graph.errors import GraphError, GraphErrorKind


class MockIntuneGraphProvider:
    def __init__(self, catalogue: DeviceInventoryCatalogue | None = None) -> None:
        self._catalogue = catalogue or DeviceInventoryCatalogue()

    def invoke(self, endpoint_key: str, path_params: dict[str, str] | None = None) -> dict[str, Any]:
        path_params = path_params or {}
        endpoint = INTUNE_ENDPOINTS.get(endpoint_key)
        if not endpoint:
            raise GraphError(GraphErrorKind.VALIDATION, f"unknown intune endpoint {endpoint_key}")

        handler = getattr(self, f"_handle_{endpoint_key}", None)
        if not handler:
            raise GraphError(GraphErrorKind.VALIDATION, f"mock handler missing for {endpoint_key}")

        return {
            "status_code": 200,
            "correlation_id": str(uuid.uuid4()),
            "versioned_path": endpoint.versioned_path,
            "data": handler(path_params),
            "synthetic": True,
            "permissions_required": {
                "delegated": list(endpoint.delegated_scopes),
                "application": list(endpoint.application_permissions),
            },
        }

    def _handle_managed_devices(self, path_params: dict[str, str]) -> dict[str, Any]:
        value = [d.to_graph_managed_device() for d in self._catalogue.list_managed_devices()]
        return {"@odata.context": "mock-intune", "value": value}

    def _handle_managed_device(self, path_params: dict[str, str]) -> dict[str, Any]:
        graph_id = path_params.get("id", "")
        for dev in self._catalogue.list_managed_devices():
            if dev.azure_ad_device_id == graph_id or dev.device_id == graph_id:
                return dev.to_graph_managed_device()
        raise GraphError(GraphErrorKind.NOT_FOUND, f"device {graph_id} not found")

    def _handle_device_compliance_policies(self, path_params: dict[str, str]) -> dict[str, Any]:
        from intune.paths import DATA_DIR
        import json

        raw = json.loads((DATA_DIR / "compliance_policies.json").read_text(encoding="utf-8"))
        return {"value": raw["policies"]}

    def _handle_device_configurations(self, path_params: dict[str, str]) -> dict[str, Any]:
        from intune.paths import DATA_DIR
        import json

        raw = json.loads((DATA_DIR / "configuration_profiles.json").read_text(encoding="utf-8"))
        return {"value": raw["profiles"]}

    def _handle_device_compliance_policy_states(self, path_params: dict[str, str]) -> dict[str, Any]:
        from intune.compliance.engine import CompliancePolicyEngine

        graph_id = path_params.get("id", "")
        device_id = graph_id.replace("AZAD-", "") if graph_id.startswith("AZAD-") else graph_id
        engine = CompliancePolicyEngine(catalogue=self._catalogue)
        result = engine.assess(device_id)
        states = [
            {
                "id": f"{f.policy_id}-{device_id}",
                "displayName": f.policy_id,
                "state": f.state,
                "settingStates": [{"reasonCode": f.reason_code}],
            }
            for f in result.findings
        ]
        return {"value": states}

    def _handle_mobile_apps(self, path_params: dict[str, str]) -> dict[str, Any]:
        from intune.paths import DATA_DIR
        import json

        raw = json.loads((DATA_DIR / "application_policies.json").read_text(encoding="utf-8"))
        return {"value": raw.get("mobile_apps", [])}

    def _handle_managed_app_policies(self, path_params: dict[str, str]) -> dict[str, Any]:
        from intune.paths import DATA_DIR
        import json

        raw = json.loads((DATA_DIR / "application_policies.json").read_text(encoding="utf-8"))
        return {"value": raw.get("app_protection_policies", [])}