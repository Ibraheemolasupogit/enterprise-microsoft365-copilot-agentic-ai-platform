"""Map residual verification debt to operational monitoring."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from enterprise_operations.paths import DATA_DIR, REPO_ROOT


def build_operational_mapping() -> dict[str, Any]:
    vd_path = REPO_ROOT / "agent_evaluation/data/verification_debt_register.json"
    items = json.loads(vd_path.read_text(encoding="utf-8")).get("items", []) if vd_path.is_file() else []
    partial_ids = {"VD-M17-RETRY-EXHAUSTION-A2A", "VD-M17-DUPLICATE-DELEGATION", "VD-M19-RUNTIME-ISOLATION"}
    alert_rules = json.loads((DATA_DIR / "alert_rules.json").read_text(encoding="utf-8"))["rules"]
    runbooks = {rb["runbook_id"]: rb for rb in json.loads((DATA_DIR / "runbooks.json").read_text(encoding="utf-8"))["runbooks"]}

    mappings: list[dict[str, Any]] = []
    for item in items:
        if item.get("id") not in partial_ids and item.get("status") != "retained":
            continue
        rb = "RB-MCP-TRANSPORT-FAILURE"
        if "A2A" in item.get("id", ""):
            rb = "RB-A2A-SPECIALIST-FAILURE"
        if "RUNTIME" in item.get("id", ""):
            rb = "RB-RUNTIME-STATE-CORRUPTION"
        mappings.append(
            {
                "debt_id": item.get("id"),
                "status": item.get("status"),
                "operational_risk": "Residual architectural limitation — monitoring does not remove weakness",
                "monitoring_requirement": "Detect recurrence via integration and orchestration audits",
                "detection_rule": next((a["alert_id"] for a in alert_rules if "RETRY" in a["alert_id"]), None),
                "response_runbook": rb,
                "runbook_present": rb in runbooks,
                "risk_owner": item.get("residual_owner") or "Programme architecture",
                "remaining_verification": item.get("requirement") or item.get("description", ""),
            }
        )

    retained_limitations = [
        "Unverified GitHub-hosted CI execution",
        "Unverified native Microsoft ALM",
        "Unverified native platform monitoring",
        "Full transitive dependency locking limitation",
        "Dependency vulnerability scanning limitation",
        "Reference-only branch protection",
        "Cryptographic release signing limitation",
    ]

    return {
        "milestone": "M22",
        "synthetic": True,
        "partial_debt_mappings": mappings,
        "retained_limitations": retained_limitations,
        "monitoring_only_closure_forbidden": True,
    }