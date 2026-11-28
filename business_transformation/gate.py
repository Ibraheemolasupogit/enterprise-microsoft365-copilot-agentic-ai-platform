"""M23 business transformation decision gate — independent sub-decisions."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from business_transformation.baseline import build_baseline_catalogue
from business_transformation.financial import build_financial_bundle
from business_transformation.paths import DATA_DIR, REPO_ROOT


def evaluate_business_transformation_gate() -> dict[str, Any]:
    failures: list[str] = []
    warnings: list[str] = []

    catalogue = build_baseline_catalogue()
    if not catalogue.get("integrity_checks_passed"):
        failures.append("baseline_integrity_failed")

    financial = build_financial_bundle()
    criteria = json.loads((DATA_DIR / "investment_criteria.json").read_text(encoding="utf-8"))

    required_fields = criteria.get("required_business_case_fields", [])
    business_case_doc = json.loads((DATA_DIR / "executive_business_case.json").read_text(encoding="utf-8"))
    missing_fields = [f for f in required_fields if f not in business_case_doc]
    business_case_complete = len(missing_fields) == 0
    if not business_case_complete:
        failures.append("business_case_incomplete")

    for owner_key in criteria.get("mandatory_owners", []):
        if not business_case_doc.get(owner_key):
            failures.append(f"missing_business_owner_{owner_key}")

    roi_am = (financial.get("roi") or {}).get("annual_amortised_incremental") or {}
    if roi_am.get("roi") is None and financial["tco"]["recurring_annual_gbp_pence"] == 0:
        warnings.append("zero_investment_edge_case")
    investment_attractive = bool(financial.get("investment_attractive", False))

    pilots = json.loads((DATA_DIR / "pilot_protocols.json").read_text(encoding="utf-8"))
    pilot_prep_ready = all(p.get("success_criteria") for p in pilots.get("protocols", []))
    if not pilot_prep_ready:
        failures.append("pilot_preparation_incomplete")

    m2 = build_report()
    m2_gate_failed = not m2["copilot_readiness"]["readiness_gate_passed"]

    m22_path = REPO_ROOT / "enterprise_operations/output/operational_readiness_assessment.json"
    m21_path = REPO_ROOT / "platform_alm/output/release_readiness_assessment.json"
    m20_path = REPO_ROOT / "agent_evaluation/output/evaluation_readiness_gate.json"
    m19_path = REPO_ROOT / "security_assurance/output/local_security_readiness_assessment.json"

    m19 = json.loads(m19_path.read_text(encoding="utf-8")) if m19_path.is_file() else {}
    m20 = json.loads(m20_path.read_text(encoding="utf-8")) if m20_path.is_file() else {}
    m21 = json.loads(m21_path.read_text(encoding="utf-8")) if m21_path.is_file() else {}
    m22 = json.loads(m22_path.read_text(encoding="utf-8")) if m22_path.is_file() else {}

    if not m19.get("local_security_assurance_gate_passed"):
        failures.append("m19_security_gate_failed")
    if not m20.get("evaluation_gate_passed"):
        failures.append("m20_evaluation_gate_failed")
    if not m21.get("local_software_release_ready"):
        failures.append("m21_release_gate_failed")
    if not m22.get("local_operational_readiness_passed"):
        failures.append("m22_operational_gate_failed")

    pilot_authorization = (
        not m2_gate_failed
        and m19.get("local_security_assurance_gate_passed")
        and m20.get("evaluation_gate_passed")
        and pilot_prep_ready
        and business_case_doc.get("human_authorization_recorded", False)
    )
    if m2_gate_failed:
        failures.append("copilot_readiness_gate_failed")
    if not business_case_doc.get("human_authorization_recorded", False):
        failures.append("missing_human_pilot_authorization")

    enterprise_rollout_authorization = pilot_authorization and not m2_gate_failed and investment_attractive
    if m2_gate_failed:
        enterprise_rollout_authorization = False

    local_m23_design_gate_passed = (
        business_case_complete and pilot_prep_ready and catalogue["integrity_checks_passed"]
    )

    if not local_m23_design_gate_passed:
        failures.append("m23_design_gate_failed")

    return {
        "milestone": "M23",
        "synthetic": True,
        "decisions": {
            "business_case_completeness": business_case_complete,
            "investment_attractiveness": investment_attractive,
            "pilot_preparation_readiness": pilot_prep_ready,
            "actual_pilot_authorization": bool(pilot_authorization),
            "enterprise_rollout_authorization": bool(enterprise_rollout_authorization),
        },
        "local_m23_business_design_gate_passed": local_m23_design_gate_passed,
        "copilot_rollout_readiness_gate_preserved": m2_gate_failed,
        "m2_blocker_count": m2["copilot_readiness"]["blockers"]["blocker_count"],
        "independent_gate_outcomes": {
            "m19_security_gate_passed": m19.get("local_security_assurance_gate_passed"),
            "m20_evaluation_gate_passed": m20.get("evaluation_gate_passed"),
            "m21_local_release_ready": m21.get("local_software_release_ready"),
            "m22_operational_readiness_passed": m22.get("local_operational_readiness_passed"),
            "m23_design_gate_passed": local_m23_design_gate_passed,
        },
        "failures": sorted(set(failures)),
        "warnings": warnings,
        "financial_snapshot": {
            "three_year_tco_gbp_pence": financial["tco"]["three_year_tco_gbp_pence"],
            "annual_estimated_cashable_benefit_gbp_pence": financial["benefits"]["annual_estimated_cashable_benefit_gbp_pence"],
            "roi_three_year_undiscounted": (financial.get("roi") or {}).get("three_year_undiscounted", {}).get("roi_three_year_simple"),
            "roi_annual_amortised": (financial.get("roi") or {}).get("annual_amortised_incremental", {}).get("roi"),
            "roai_estimate": financial["roai"].get("roai"),
            "roai_status": financial["roai"].get("status"),
            "npv_gbp_pence": financial["npv"]["npv_gbp_pence"],
            "investment_attractive_npv": investment_attractive,
            "realised_roi": None,
            "realised_roai": None,
        },
        "production_deployment_authorized": False,
    }