"""Mock Microsoft Graph provider backed by M4 canonical dataset."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

from enterprise.paths import CANONICAL_DATASET as ENT_CANONICAL
from m365.graph.contracts import ENDPOINTS, GraphRequest, GraphResponse
from m365.graph.errors import GraphError, GraphErrorKind
from m365.paths import CANONICAL_DATASET

SYNTHETIC_MARKERS = ("SYN", "synthetic@", "novahealthcare.example", "entra-STAFF")


def _load_dataset() -> dict[str, Any]:
    path = CANONICAL_DATASET if CANONICAL_DATASET.exists() else ENT_CANONICAL
    return json.loads(path.read_text(encoding="utf-8"))


class MockGraphProvider:
    def __init__(self, dataset: dict[str, Any] | None = None) -> None:
        self._dataset = dataset or _load_dataset()
        self._page_size = 10

    def invoke(self, request: GraphRequest) -> GraphResponse:
        correlation_id = request.correlation_id or str(uuid.uuid4())
        endpoint = ENDPOINTS.get(request.endpoint_key)
        if not endpoint:
            raise GraphError(GraphErrorKind.VALIDATION, f"unknown endpoint {request.endpoint_key}")

        path = endpoint.path
        for key, value in request.path_params.items():
            path = path.replace("{" + key + "}", value)

        handler = getattr(self, f"_handle_{request.endpoint_key}", None)
        if handler is None:
            raise GraphError(GraphErrorKind.VALIDATION, f"mock handler missing for {request.endpoint_key}")

        data = handler(request, path)
        return GraphResponse(
            status_code=200,
            data=data,
            correlation_id=correlation_id,
            synthetic=True,
        )

    def _page(self, items: list[dict[str, Any]], skip: int) -> dict[str, Any]:
        chunk = items[skip : skip + self._page_size]
        payload: dict[str, Any] = {"@odata.context": "mock", "value": chunk}
        if skip + self._page_size < len(items):
            payload["@odata.nextLink"] = f"mock://next?skip={skip + self._page_size}"
        return payload

    def fetch_page(self, endpoint_key: str, next_link: str | None) -> dict[str, Any]:
        skip = 0
        if next_link and "skip=" in next_link:
            skip = int(next_link.split("skip=")[-1])
        if endpoint_key == "users":
            users = self._graph_users()
            return self._page(users, skip)
        if endpoint_key == "groups":
            return self._page(self._graph_groups(), skip)
        raise GraphError(GraphErrorKind.PAGINATION_FAILED, f"pagination not supported for {endpoint_key}")

    def _handle_organization(self, request: GraphRequest, path: str) -> dict[str, Any]:
        return {
            "value": [
                {
                    "id": "mock-org-id",
                    "displayName": "NOVA Healthcare Services (fictional)",
                    "countryLetterCode": "GB",
                    "preferredLanguage": "en-GB",
                }
            ]
        }

    def _handle_users(self, request: GraphRequest, path: str) -> dict[str, Any]:
        skip = int(request.query.get("$skip", "0"))
        users = self._graph_users()
        return self._page(users, skip)

    def _handle_user(self, request: GraphRequest, path: str) -> dict[str, Any]:
        uid = request.path_params.get("id", "")
        for user in self._graph_users():
            if user["id"] == uid or user["userPrincipalName"] == uid:
                return user
        raise GraphError(GraphErrorKind.NOT_FOUND, f"user {uid} not found")

    def _handle_groups(self, request: GraphRequest, path: str) -> dict[str, Any]:
        skip = int(request.query.get("$skip", "0"))
        return self._page(self._graph_groups(), skip)

    def _handle_group_members(self, request: GraphRequest, path: str) -> dict[str, Any]:
        gid = request.path_params.get("id")
        members = []
        for m in self._dataset["identity"]["group_memberships"]:
            if m["group_id"] == gid:
                members.append({"@odata.type": "#microsoft.graph.user", "id": m["entra_object_id_synthetic"]})
        return {"value": members}

    def _handle_subscribed_skus(self, request: GraphRequest, path: str) -> dict[str, Any]:
        return {
            "value": [
                {
                    "skuId": "mock-e3",
                    "skuPartNumber": "SPE_E3",
                    "capabilityStatus": "Enabled",
                    "consumedUnits": 48,
                    "prepaidUnits": {"enabled": 8200},
                    "servicePlans": [],
                },
                {
                    "skuId": "mock-copilot",
                    "skuPartNumber": "Microsoft_365_Copilot",
                    "capabilityStatus": "Suspended",
                    "consumedUnits": 0,
                    "prepaidUnits": {"enabled": 0},
                },
            ]
        }

    def _handle_directory_roles(self, request: GraphRequest, path: str) -> dict[str, Any]:
        return {
            "value": [
                {
                    "id": "role-global-admin",
                    "displayName": "Global Administrator",
                    "description": "Synthetic standing role (M2 gap)",
                }
            ]
        }

    def _handle_license_details(self, request: GraphRequest, path: str) -> dict[str, Any]:
        uid = request.path_params.get("id")
        details = []
        for lic in self._dataset["identity"]["licence_assignments"]:
            if lic["entra_object_id_synthetic"] == uid:
                details.append(
                    {
                        "skuId": lic["assignment_id"],
                        "skuPartNumber": "SPE_E3" if "E3" in lic["sku"] else "SPE_F3",
                        "servicePlans": [],
                    }
                )
        return {"value": details}

    def _graph_users(self) -> list[dict[str, Any]]:
        return [
            {
                "id": u["entra_object_id_synthetic"],
                "userPrincipalName": u["user_principal_name"],
                "displayName": u["user_principal_name"].split("@")[0],
                "accountEnabled": u["account_enabled"],
                "usageLocation": "GB",
                "employeeId": u["employee_id"],
            }
            for u in self._dataset["identity"]["entra_users"]
        ]

    def _graph_groups(self) -> list[dict[str, Any]]:
        return [
            {
                "id": g["group_id"],
                "displayName": g["display_name"],
                "groupTypes": ["Unified"] if g["group_id"].startswith("GRP") else [],
                "securityEnabled": g.get("group_type") == "security",
            }
            for g in self._dataset["identity"]["entra_groups"]
        ]

    @staticmethod
    def assert_no_live_synthetic_identity(identifier: str) -> None:
        if any(marker.lower() in identifier.lower() for marker in SYNTHETIC_MARKERS):
            raise GraphError(
                GraphErrorKind.LIVE_PROVIDER_BLOCKED,
                "synthetic identifier cannot be sent to a live tenant",
            )