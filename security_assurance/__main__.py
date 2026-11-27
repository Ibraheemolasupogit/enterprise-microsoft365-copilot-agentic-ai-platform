"""Generate M19 security assurance evidence artefacts."""

from __future__ import annotations

import json

from security_assurance.audit_contract import integrity_digest
from security_assurance.paths import DATA_DIR, DOCS_DIR, OUTPUT_DIR, REPO_ROOT
from security_assurance.readiness_gate import evaluate_local_security_gate
from security_assurance.scenarios.runner import run_security_evaluation


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    evaluation = run_security_evaluation()

    _write("security_evaluation_report.json", evaluation)

    manifest_files = [
        "security_assurance/data/control_catalogue.json",
        "security_assurance/data/principal_capability_matrix.json",
        "security_assurance/data/human_approval_policy.json",
        "security_assurance/data/residual_risks.json",
        "docs/security/enterprise-threat-model.md",
        "docs/architecture/decisions/ADR-029-unified-security-governance-human-approval.md",
    ]
    evidence_manifest = {
        "manifest_id": "NOVA-M19-EVIDENCE-INTEGRITY",
        "synthetic": True,
        "integrity_sha256": integrity_digest(manifest_files, str(REPO_ROOT)),
        "artefacts": manifest_files,
        "local_sqlite_not_immutable": True,
        "immutable_production_audit_claimed": False,
    }
    _write("evidence_integrity_manifest.json", evidence_manifest)
    gate = evaluate_local_security_gate(scenario_results=evaluation, evidence_manifest=evidence_manifest)
    _write("local_security_readiness_assessment.json", gate)
    _write(
        "adversarial_test_evidence.json",
        {
            "milestone": "M19",
            "synthetic": True,
            "primary_test_module": "tests/test_m19_targeted_audit.py",
            "scenario_evaluation_passed": evaluation.get("passed"),
            "gate_passed": gate.get("local_security_assurance_gate_passed"),
        },
    )

    _write(
        "security_operating_posture.json",
        {
            "milestone": "M19",
            "synthetic": True,
            "local_security_assurance_gate_passed": gate["local_security_assurance_gate_passed"],
            "m2_maturity_score": gate["m2_maturity_score"],
            "m2_copilot_blockers": gate["m2_copilot_blockers"],
            "copilot_rollout_readiness_changed": False,
            "production_deployment_authorized": False,
            "native_platform_security_verified": False,
            "nhs_accreditation_claimed": False,
            "m16_m17_reliability_debt_retained": True,
            "m18_native_verified": False,
        },
    )

    for src in DATA_DIR.glob("*.json"):
        dest = OUTPUT_DIR / src.name
        dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    return 0 if evaluation.get("passed") and gate.get("local_security_assurance_gate_passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())