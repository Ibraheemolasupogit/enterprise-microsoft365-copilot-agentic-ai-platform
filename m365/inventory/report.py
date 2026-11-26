"""Deterministic M365 admin inventory reports (mock-backed)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from m365.graph.client import GraphClient
from m365.graph.contracts import GraphRequest
from m365.paths import CANONICAL_DATASET, OUTPUT_DIR


def build_inventory_report() -> dict[str, Any]:
    client = GraphClient(mode="mock")
    org = client.request(GraphRequest(endpoint_key="organization")).data
    skus = client.request(GraphRequest(endpoint_key="subscribed_skus")).data
    roles = client.request(GraphRequest(endpoint_key="directory_roles")).data
    groups = client.request(GraphRequest(endpoint_key="groups")).data
    users_page = client.request(GraphRequest(endpoint_key="users")).data

    dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))

    report = {
        "synthetic": True,
        "disclaimer": "Deterministic report from mock Graph provider and M4 data",
        "organization": org,
        "subscribed_skus": skus,
        "directory_roles": roles,
        "groups_summary": groups,
        "users_sample_count": len(users_page.get("value", [])) if isinstance(users_page, dict) else 0,
        "users_total_mock": len(client.list_all_users()),
        "teams_workspaces": dataset["digital_workplace"]["teams_workspaces"],
        "sharepoint_resources": dataset["digital_workplace"]["sharepoint_resources"],
        "devices": dataset["digital_workplace"]["devices"],
        "entra_groups": dataset["identity"]["entra_groups"],
        "licence_assignments_count": len(dataset["identity"]["licence_assignments"]),
    }
    return report


def write_inventory_report() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "m365_inventory_report.json"
    report = build_inventory_report()
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path