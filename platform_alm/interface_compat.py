"""REST/MCP/A2A interface compatibility — approved baseline vs candidate release."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from integration.services.catalogue import EnterpriseToolCatalogue
from platform_alm.paths import DATA_DIR, REPO_ROOT


def load_approved_baseline() -> dict[str, Any]:
    path = DATA_DIR / "interface_baseline" / "approved_interface_contract.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _current_rest_paths() -> set[str]:
    spec = REPO_ROOT / "integration" / "rest" / "openapi.yaml"
    if not spec.is_file():
        return set()
    paths = set(re.findall(r"^\s+(/v1/[^\s:]+):", spec.read_text(encoding="utf-8"), re.MULTILINE))
    return paths


def _schema_required_properties(schema: dict[str, Any]) -> list[str]:
    return sorted(schema.get("required") or [])


def _current_mcp_tools() -> dict[str, dict[str, Any]]:
    catalogue = EnterpriseToolCatalogue()
    out: dict[str, dict[str, Any]] = {}
    for tool in catalogue.list_tools():
        schema = tool.get("input_schema") or {}
        out[tool["mcp_name"]] = {
            "required_properties": _schema_required_properties(schema),
            "required_permissions": sorted(tool.get("required_permissions") or []),
            "output_contract": tool.get("output_contract"),
        }
    return out


def _current_a2a_skills() -> dict[str, list[str]]:
    reg = json.loads((REPO_ROOT / "multi_agent" / "data" / "agent_registry.json").read_text(encoding="utf-8"))
    skills: dict[str, list[str]] = {}
    for agent in reg.get("agents", []):
        if agent.get("skills"):
            skills[agent["agent_id"]] = sorted(agent["skills"])
    return skills


def compare_interface_contracts() -> dict[str, Any]:
    baseline = load_approved_baseline()
    breaking: list[dict[str, str]] = []

    approved_paths = set(baseline.get("rest_openapi_paths") or [])
    current_paths = _current_rest_paths()
    for path in sorted(approved_paths - current_paths):
        breaking.append({"kind": "REST_ENDPOINT_REMOVED", "detail": path})
    for path in sorted(current_paths - approved_paths):
        breaking.append({"kind": "REST_ENDPOINT_ADDED", "detail": path, "requires_version_increment": True})

    approved_tools = {t["mcp_name"]: t for t in baseline.get("mcp_tools") or []}
    current_tools = _current_mcp_tools()
    for name in sorted(approved_tools.keys() - current_tools.keys()):
        breaking.append({"kind": "MCP_TOOL_REMOVED", "detail": name})
    for name, approved in approved_tools.items():
        current = current_tools.get(name)
        if not current:
            continue
        approved_req = set(approved.get("required_properties") or [])
        current_req = set(current.get("required_properties") or [])
        if not approved_req.issubset(current_req) or len(current_req) > len(approved_req):
            breaking.append(
                {
                    "kind": "MCP_INCOMPATIBLE_REQUIRED_PARAMETERS",
                    "detail": name,
                    "approved": sorted(approved_req),
                    "current": sorted(current_req),
                }
            )
        approved_perm = set(approved.get("required_permissions") or [])
        current_perm = set(current.get("required_permissions") or [])
        if current_perm and approved_perm and current_perm < approved_perm:
            breaking.append({"kind": "PERMISSION_EXPANSION", "detail": name})
        if approved.get("output_contract") != current.get("output_contract"):
            breaking.append(
                {
                    "kind": "INCOMPATIBLE_RESPONSE_CONTRACT",
                    "detail": name,
                    "approved": str(approved.get("output_contract")),
                    "current": str(current.get("output_contract")),
                }
            )

    approved_skills = baseline.get("a2a_agent_skills") or {}
    current_skills = _current_a2a_skills()
    for agent_id, skills in approved_skills.items():
        current = set(current_skills.get(agent_id) or [])
        for skill in skills:
            if skill not in current:
                breaking.append({"kind": "A2A_CAPABILITY_REMOVED", "detail": f"{agent_id}:{skill}"})

    hard_breaks = [
        b
        for b in breaking
        if b["kind"]
        in {
            "REST_ENDPOINT_REMOVED",
            "MCP_TOOL_REMOVED",
            "MCP_INCOMPATIBLE_REQUIRED_PARAMETERS",
            "INCOMPATIBLE_RESPONSE_CONTRACT",
            "A2A_CAPABILITY_REMOVED",
            "PERMISSION_EXPANSION",
        }
    ]
    return {
        "passed": not hard_breaks,
        "breaking_changes": hard_breaks,
        "advisory_changes": [b for b in breaking if b not in hard_breaks],
        "baseline_id": baseline.get("baseline_id"),
        "approved_at_commit": baseline.get("approved_at_commit"),
        "candidate_source": "working_tree",
    }


def validate_compatibility() -> dict[str, Any]:
    return compare_interface_contracts()