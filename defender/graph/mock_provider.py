"""Mock Microsoft Graph security API operations."""

from __future__ import annotations

import json
from typing import Any

from defender.correlation.engine import IncidentCorrelationEngine
from defender.paths import DATA_DIR

GRAPH_API_VERSION = "v1.0"
SECURITY_BETA_VERSION = "beta"

DOCUMENTED_OPERATIONS = [
    {
        "operation": "GET /security/alerts",
        "api_version": GRAPH_API_VERSION,
        "permission": "SecurityEvents.Read.All",
        "synthetic": True,
    },
    {
        "operation": "GET /security/incidents",
        "api_version": GRAPH_API_VERSION,
        "permission": "SecurityIncident.Read.All",
        "synthetic": True,
    },
    {
        "operation": "PATCH /security/incidents/{id}",
        "api_version": GRAPH_API_VERSION,
        "permission": "SecurityIncident.ReadWrite.All",
        "synthetic": True,
        "mutation": True,
    },
    {
        "operation": "POST /security/incidents/{id}/assign",
        "api_version": SECURITY_BETA_VERSION,
        "permission": "SecurityIncident.ReadWrite.All",
        "synthetic": True,
        "mutation": True,
    },
]


class MockDefenderGraphProvider:
    def __init__(self) -> None:
        self._engine = IncidentCorrelationEngine()

    def invoke(self, operation: str) -> dict[str, Any]:
        handlers = {
            "security_alerts": self._alerts,
            "security_incidents": self._incidents,
            "operations_catalogue": self._catalogue,
        }
        handler = handlers.get(operation)
        if not handler:
            return {
                "status_code": 400,
                "error": "unknown_operation",
                "synthetic": True,
            }
        return handler()

    def _alerts(self) -> dict[str, Any]:
        alerts = [a.to_dict() for a in self._engine.list_alerts()]
        return {
            "status_code": 200,
            "@odata.context": f"https://graph.microsoft.com/{GRAPH_API_VERSION}/$metadata#security/alerts",
            "value": alerts,
            "api_version": GRAPH_API_VERSION,
            "synthetic": True,
        }

    def _incidents(self) -> dict[str, Any]:
        incidents = [i.to_dict() for i in self._engine.correlate()]
        return {
            "status_code": 200,
            "@odata.context": f"https://graph.microsoft.com/{GRAPH_API_VERSION}/$metadata#security/incidents",
            "value": incidents,
            "api_version": GRAPH_API_VERSION,
            "synthetic": True,
        }

    def _catalogue(self) -> dict[str, Any]:
        return {
            "status_code": 200,
            "operations": DOCUMENTED_OPERATIONS,
            "synthetic": True,
        }


def load_graph_permissions_matrix() -> dict[str, Any]:
    return {
        "matrix_id": "NOVA-DEFENDER-GRAPH-001",
        "api_versions": [GRAPH_API_VERSION, SECURITY_BETA_VERSION],
        "operations": DOCUMENTED_OPERATIONS,
        "synthetic": True,
        "fixtures_path": str(DATA_DIR / "security_alerts.json"),
    }