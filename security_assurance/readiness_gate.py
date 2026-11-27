"""Executable local M19 security readiness assessment — does not alter M2 Copilot gate."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from security_assurance.audit_contract import verify_evidence_integrity_manifest
from security_assurance.paths import DATA_DIR, OUTPUT_DIR, REPO_ROOT


@dataclass
class GateCriterion:
    gate_id: str
    name: str
    passed: bool
    evidence: str
    status_label: str
    residual_notes: str


def evaluate_local_security_gate(
    *,
    scenario_results: dict[str, Any],
    evidence_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Measure M19 local assurance; preserve M2 maturity and blocker count."""
    report = build_report()
    maturity = report["maturity"]["overall_maturity_score"]
    blockers = report["copilot_readiness"]["blockers"]["blocker_count"]

    criteria: list[GateCriterion] = []
    catalogue = json.loads((DATA_DIR / "control_catalogue.json").read_text(encoding="utf-8"))
    tested_controls = sum(1 for c in catalogue["controls"] if c.get("implementation_status") in ("tested", "implemented"))
    total_controls = len(catalogue["controls"])

    criteria.append(
        GateCriterion(
            "GATE-AUTHN",
            "Authentication before protected execution",
            scenario_results.get("transport_authentication", {}).get("passed", False),
            "tests/test_m19_security_assurance.py",
            "tested",
            "Synthetic fixture authentication only",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-LEAST-PRIV",
            "Least privilege and RBAC default deny",
            scenario_results.get("principal_matrix", {}).get("passed", False),
            "security_assurance/data/principal_capability_matrix.json",
            "tested",
            "Simulated Entra RBAC matrix",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-APPROVAL",
            "Approval integrity and transactional enforcement",
            scenario_results.get("approval_adversarial", {}).get("passed", False),
            "tests/test_m19_security_assurance.py",
            "tested",
            "SQLite M13 backend",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-KNOWLEDGE",
            "Knowledge and evidence authorization",
            scenario_results.get("scenario_c", {}).get("passed", False),
            "copilot/knowledge_agent",
            "tested",
            "Local retrieval — not native Copilot",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-DELEGATION",
            "Delegation and task access assertions",
            scenario_results.get("scenario_f", {}).get("passed", False),
            "multi_agent/security",
            "tested",
            "Synthetic HMAC — not Entra workload identity",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-PARTNER",
            "External partner isolation and sanitization",
            scenario_results.get("scenario_g", {}).get("passed", False),
            "salesforce",
            "tested",
            "No live Salesforce tenant",
        )
    )
    criteria.append(
        GateCriterion(
            "GATE-AUDIT",
            "Audit sanitization",
            scenario_results.get("audit_sanitization", {}).get("passed", False),
            "security_assurance/audit_contract.py",
            "implemented",
            "Local audit records are not immutable SIEM",
        )
    )

    manifest = evidence_manifest
    if manifest is None and (OUTPUT_DIR / "evidence_integrity_manifest.json").is_file():
        manifest = json.loads((OUTPUT_DIR / "evidence_integrity_manifest.json").read_text(encoding="utf-8"))
    manifest_ok = True
    manifest_reasons: list[str] = []
    if manifest:
        manifest_ok, manifest_reasons = verify_evidence_integrity_manifest(manifest, repo_root=str(REPO_ROOT))
    criteria.append(
        GateCriterion(
            "GATE-EVIDENCE",
            "Evidence integrity manifest",
            manifest_ok,
            "security_assurance/output/evidence_integrity_manifest.json",
            "tested" if manifest_ok else "failed",
            "Local hash manifest — not production immutable audit",
        )
    )
    policy_binding = scenario_results.get("human_approval_policy_binding", {}).get("passed", False)
    criteria.append(
        GateCriterion(
            "GATE-HUMAN-POLICY",
            "Human approval policy bound to enforcement",
            bool(policy_binding),
            "security_assurance/data/human_approval_policy.json",
            "tested" if policy_binding else "failed",
            "Policy categories mapped to TransactionAuthorizationEngine",
        )
    )
    all_passed = all(c.passed for c in criteria)
    residual = json.loads((DATA_DIR / "residual_risks.json").read_text(encoding="utf-8"))
    mandatory_failed = [
        k
        for k, v in scenario_results.items()
        if isinstance(v, dict)
        and k
        not in ("evaluation_id", "control_catalogue_id", "disclaimer", "passed")
        and v.get("mandatory", True)
        and v.get("passed") is False
    ]

    return {
        "assessment_id": "NOVA-M19-LOCAL-SECURITY-GATE",
        "synthetic": True,
        "local_security_assurance_gate_passed": all_passed,
        "criteria_passed": sum(1 for c in criteria if c.passed),
        "criteria_total": len(criteria),
        "criteria": [c.__dict__ for c in criteria],
        "controls_tested_ratio": f"{tested_controls}/{total_controls}",
        "m2_maturity_score": maturity,
        "m2_maturity_expected": M2_EXPECTED_MATURITY,
        "m2_copilot_blockers": blockers,
        "m2_copilot_blockers_expected": M2_EXPECTED_BLOCKERS,
        "copilot_rollout_readiness_changed": False,
        "production_deployment_authorized": False,
        "native_platform_security_readiness": "unverified",
        "high_impact_open_findings": [r for r in residual["risks"] if r.get("severity") in ("High", "Critical") and r.get("status") == "Open"],
        "manifest_integrity_ok": manifest_ok,
        "manifest_integrity_reasons": manifest_reasons,
        "mandatory_control_failures": mandatory_failed,
        "disclaimer": "Passing local M19 tests does not approve Copilot rollout or production deployment.",
        "manifest_checksum_path": str(REPO_ROOT / "enterprise" / "output" / "manifest.json"),
    }