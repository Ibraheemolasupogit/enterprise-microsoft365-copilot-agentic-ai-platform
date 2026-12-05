"""M25 assessment checks."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from azure_deployment.paths import DATA_DIR, REPO_ROOT
from portfolio_assurance.paths import CANONICAL_DATA_CHECKSUM


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_required_documents() -> list[str]:
    required = _load_json(DATA_DIR / "required_documents.json")["documents"]
    return [f"MISSING_DOC:{rel}" for rel in required if not (REPO_ROOT / rel).is_file()]


def check_m24_portfolio_gate_intact() -> list[str]:
    """Evaluate M24 in-process — do not rely on stale portfolio_assurance_gate.json after regression."""
    from portfolio_assurance.gate import evaluate_portfolio_gate

    path = REPO_ROOT / "portfolio_assurance/output/portfolio_assurance_gate.json"
    if not path.is_file():
        return ["MISSING_M24_GATE_EVIDENCE"]
    gate = evaluate_portfolio_gate()
    failures: list[str] = []
    if not gate.get("portfolio_assurance_gate_passed"):
        failures.extend(gate.get("failures") or ["M24_PORTFOLIO_GATE_NOT_PASSED"])
    if gate.get("native_deployment_authorised"):
        failures.append("M24_NATIVE_DEPLOYMENT_INCORRECTLY_AUTHORISED")
    if gate.get("programme_milestones_complete") != 24:
        failures.append("M24_MILESTONE_COUNT_CHANGED")
    return failures


def check_m2_and_m4_invariants() -> list[str]:
    failures: list[str] = []
    manifest = REPO_ROOT / "enterprise/output/manifest.json"
    if manifest.is_file():
        checksum = _load_json(manifest).get("checksum_sha256")
        if checksum != CANONICAL_DATA_CHECKSUM:
            failures.append("M4_CANONICAL_CHECKSUM_MISMATCH")
    report = build_report()
    if report["maturity"]["overall_maturity_score"] != M2_EXPECTED_MATURITY:
        failures.append("M2_MATURITY_CHANGED")
    if report["copilot_readiness"]["blockers"]["blocker_count"] != M2_EXPECTED_BLOCKERS:
        failures.append("M2_BLOCKER_COUNT_CHANGED")
    if report["copilot_readiness"].get("readiness_gate_passed"):
        failures.append("M2_COPILOT_GATE_FALSELY_PASSED")
    return failures


def check_dependency_pins() -> list[str]:
    failures: list[str] = []
    mcp_req = (REPO_ROOT / "integration/requirements-mcp.txt").read_text(encoding="utf-8")
    a2a_req = (REPO_ROOT / "multi_agent/requirements-a2a.txt").read_text(encoding="utf-8")
    if "mcp==1.30.0" not in mcp_req:
        failures.append("MCP_PIN_CHANGED")
    if "a2a-sdk[http-server]==1.3.1" not in a2a_req:
        failures.append("A2A_PIN_CHANGED")
    return failures


def check_authorisation_fail_closed(gate_payload: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    if gate_payload.get("cloud_provisioning_authorised"):
        failures.append("CLOUD_PROVISIONING_INCORRECTLY_AUTHORISED")
    if gate_payload.get("native_production_deployment_authorised"):
        failures.append("NATIVE_PRODUCTION_INCORRECTLY_AUTHORISED")
    return failures


def check_readme_m24_intact() -> list[str]:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    failures: list[str] = []
    if "24/24 milestones completed" not in readme:
        failures.append("README_M24_MILESTONE_CLAIM_MISSING")
    if re.search(r"native deployment authorised", readme, re.I):
        failures.append("README_NATIVE_DEPLOYMENT_AUTHORISED")
    return failures