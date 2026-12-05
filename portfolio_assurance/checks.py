"""Individual M24 portfolio assurance checks."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from portfolio_assurance.paths import CANONICAL_DATA_CHECKSUM, DATA_DIR, DOCS_PORTFOLIO, REPO_ROOT


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_canonical_synthetic_data() -> list[str]:
    failures: list[str] = []
    manifest = REPO_ROOT / "enterprise" / "output" / "manifest.json"
    if not manifest.is_file():
        return ["MISSING_M4_MANIFEST"]
    checksum = _load_json(manifest).get("checksum_sha256")
    if checksum != CANONICAL_DATA_CHECKSUM:
        failures.append("M4_CANONICAL_CHECKSUM_MISMATCH")
    return failures


def check_m2_gate_unchanged() -> list[str]:
    from assessment.engine.report import build_report
    from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY

    report = build_report()
    failures: list[str] = []
    if report["maturity"]["overall_maturity_score"] != M2_EXPECTED_MATURITY:
        failures.append("M2_MATURITY_CHANGED")
    if report["copilot_readiness"]["blockers"]["blocker_count"] != M2_EXPECTED_BLOCKERS:
        failures.append("M2_BLOCKER_COUNT_CHANGED")
    if report["copilot_readiness"].get("readiness_gate_passed"):
        failures.append("M2_COPILOT_GATE_FALSELY_PASSED")
    return failures


def check_prior_gates() -> list[str]:
    import os

    failures: list[str] = []
    live_after_regression = os.environ.get("NOVA_DELIVERY_REGRESSION_VERIFIED") == "1"
    gate_files = {
        "M19": (REPO_ROOT / "security_assurance/output/local_security_readiness_assessment.json", "local_security_assurance_gate_passed"),
        "M20": (REPO_ROOT / "agent_evaluation/output/evaluation_readiness_gate.json", "evaluation_gate_passed"),
        "M21": (REPO_ROOT / "platform_alm/output/release_readiness_assessment.json", "local_software_release_ready"),
        "M22": (REPO_ROOT / "enterprise_operations/output/operational_readiness_assessment.json", "local_operational_readiness_passed"),
        "M23": (REPO_ROOT / "business_transformation/output/business_transformation_gate.json", "local_m23_business_design_gate_passed"),
    }
    for label, (path, passed_key) in gate_files.items():
        if not path.is_file():
            failures.append(f"MISSING_{label}_GATE_EVIDENCE")
            continue
        if live_after_regression and label == "M19":
            from security_assurance.scenarios.runner import run_security_evaluation

            if not run_security_evaluation().get("passed"):
                failures.append(f"{label}_GATE_NOT_PASSED")
            continue
        if live_after_regression and label == "M20":
            from agent_evaluation.gate import evaluate_gate

            payload = _load_json(path)
            if os.environ.get("NOVA_SKIP_GATE_RERUN") != "1":
                import subprocess
                import sys

                subprocess.run([sys.executable, "-m", "agent_evaluation"], cwd=REPO_ROOT, check=False)
                payload = _load_json(path)
            if not payload.get(passed_key):
                failures.append(f"{label}_GATE_NOT_PASSED")
            continue
        if live_after_regression and label == "M21":
            from platform_alm.gates import evaluate_gates

            skip = os.environ.get("NOVA_SKIP_GATE_RERUN") == "1"
            gates = evaluate_gates(execute_m19_m20=not skip)
            if not gates["gates"]["E_local_release_readiness"].get("passed"):
                failures.append(f"{label}_GATE_NOT_PASSED")
            continue
        payload = _load_json(path)
        if not payload.get(passed_key):
            failures.append(f"{label}_GATE_NOT_PASSED")
    m23_path = gate_files["M23"][0]
    m23 = _load_json(m23_path) if m23_path.is_file() else {}
    decisions = m23.get("decisions", {})
    if decisions.get("actual_pilot_authorization"):
        failures.append("M23_PILOT_INCORRECTLY_AUTHORISED")
    if decisions.get("enterprise_rollout_authorization"):
        failures.append("M23_ROLLOUT_INCORRECTLY_AUTHORISED")
    if decisions.get("investment_attractive_npv"):
        failures.append("M23_INVESTMENT_FALSELY_ATTRACTIVE")
    return failures


def check_financial_claims() -> list[str]:
    from business_transformation.financial import build_financial_bundle, npv_reconciliation, pence_to_gbp

    failures: list[str] = []
    bundle = build_financial_bundle()
    tco = bundle["tco"]["three_year_tco_gbp_pence"]
    expected_tco = 125_518_000
    if tco != expected_tco:
        failures.append("TCO_MISMATCH")
    npv = bundle["npv"]["npv_gbp_pence"]
    if npv != -116_498_374:
        failures.append("NPV_MISMATCH")
    recon = npv_reconciliation(schedule=bundle["cash_flow_schedule"], discount_rate=bundle["npv"]["discount_rate"])
    if not recon["schedule_rows_match_npv_calculation"]:
        failures.append("NPV_SCHEDULE_INCONSISTENT")
    roi = bundle["roi"]["three_year_undiscounted"]["roi_three_year_simple"]
    if roi is None or roi > -0.98 or roi < -0.999:
        failures.append("ROI_HEADLINE_MISMATCH")
    if bundle.get("actual_realised_roi") is not None or bundle.get("actual_realised_roai") is not None:
        failures.append("REALISED_VALUE_SHOULD_BE_NULL")
    # Independent reconciliation (do not call gate implementation only)
    annual_cash = bundle["benefits"]["annual_estimated_cashable_benefit_gbp_pence"]
    if annual_cash != 466_560:
        failures.append("ANNUAL_CASHABLE_BENEFIT_MISMATCH")
    if pence_to_gbp(tco) != 1_255_180.0:
        failures.append("TCO_GBP_DISPLAY_MISMATCH")
    return failures


def check_required_portfolio_docs() -> list[str]:
    required = json.loads((DATA_DIR / "required_portfolio_documents.json").read_text(encoding="utf-8"))["documents"]
    return [f"MISSING_PORTFOLIO_DOC:{rel}" for rel in required if not (REPO_ROOT / rel).is_file()]


def check_readme_honesty() -> list[str]:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    failures: list[str] = []
    if re.search(r"!\[.*\]\(https://github\.com.*action", readme, re.I):
        failures.append("README_UNVERIFIED_CI_BADGE")
    if re.search(r"\b(live NHS production|NHS production system)\b", readme, re.I):
        if not re.search(r"\bnot\b.{0,40}\b(live NHS|NHS production)\b", readme, re.I):
            failures.append("README_LIVE_NHS_CLAIM")
    if re.search(r"100%\s+production\s+readiness", readme, re.I):
        failures.append("README_FALSE_PRODUCTION_READINESS")
    if "native deployment authorised" in readme.lower():
        failures.append("README_NATIVE_DEPLOYMENT_AUTHORISED")
    return failures


def check_evidence_catalogue(catalogue: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    for entry in catalogue.get("entries", []):
        for key in ("evidence_path", "source_code_path"):
            rel = entry.get(key)
            if not rel:
                continue
            path = REPO_ROOT / rel
            if not path.is_file():
                failures.append(f"BROKEN_CATALOGUE_REF:{rel}")
    return failures


def check_internal_links(doc_path: Path) -> list[str]:
    failures: list[str] = []
    text = doc_path.read_text(encoding="utf-8")
    for match in re.finditer(r"\]\((docs/[^)#]+\.md)\)", text):
        target = REPO_ROOT / match.group(1)
        if not target.is_file():
            failures.append(f"BROKEN_LINK:{doc_path.relative_to(REPO_ROOT)}->{match.group(1)}")
    return failures


def check_portfolio_link_integrity() -> list[str]:
    failures: list[str] = []
    if not DOCS_PORTFOLIO.is_dir():
        return ["MISSING_DOCS_PORTFOLIO"]
    for md in DOCS_PORTFOLIO.rglob("*.md"):
        failures.extend(check_internal_links(md))
    readme_failures = check_internal_links(REPO_ROOT / "README.md")
    failures.extend(readme_failures[:20])
    return failures