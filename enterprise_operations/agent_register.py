"""Agent operating register extending enterprise governance inventory."""

from __future__ import annotations

import json
from typing import Any

from enterprise_operations.paths import DATA_DIR, REPO_ROOT


def load_operating_register() -> dict[str, Any]:
    return json.loads((DATA_DIR / "agent_operating_register.json").read_text(encoding="utf-8"))


def enrich_register_from_dataset() -> dict[str, Any]:
    register = load_operating_register()
    dataset_path = REPO_ROOT / "enterprise/output/canonical_dataset.json"
    agent_defs: list[dict[str, Any]] = []
    if dataset_path.is_file():
        agent_defs = json.loads(dataset_path.read_text(encoding="utf-8")).get("agent_governance", {}).get(
            "agent_definitions", []
        )

    by_id = {a["agent_id"]: a for a in register.get("agents", [])}
    for defn in agent_defs:
        agent_id = defn.get("agent_id")
        if agent_id and agent_id not in by_id:
            by_id[agent_id] = {
                "agent_id": agent_id,
                "purpose": defn.get("purpose", "unspecified"),
                "lifecycle_state": "approved_for_local_release",
                "native_tenant_operational": False,
            }

    return {
        **register,
        "agents": list(by_id.values()),
        "m365_agent_management_reference": {
            "product": "Microsoft Copilot Studio / Agent 365",
            "native_operational_claimed": False,
            "note": "Agent 365 management capabilities are reference architecture only until authorised tenant validation.",
            "documentation": "https://learn.microsoft.com/microsoft-365/admin/manage/manage-agents",
        },
    }