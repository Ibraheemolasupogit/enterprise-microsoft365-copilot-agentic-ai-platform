"""M21 release readiness and ALM evidence generation."""

from __future__ import annotations

import argparse
import json
import sys

from platform_alm.agent_package import build_package_zip, verify_package_contents
from platform_alm.ci_assessment import assess_ci_gap
from platform_alm.env_config import validate_all
from platform_alm.gates import evaluate_gates
from platform_alm.interface_compat import validate_compatibility
from platform_alm.paths import OUTPUT_DIR
from platform_alm.power_platform_inventory import validate_dependencies
from platform_alm.promotion import assess_promotion
from platform_alm.release_manifest import build_release_manifest, validate_manifest
from platform_alm.rollback import plan_rollback


def _write(name: str, payload: dict) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NOVA M21 platform ALM and release readiness (local).")
    parser.add_argument(
        "--run-full-validate",
        action="store_true",
        help="Also execute validate-repo.sh inside gate A (expensive; default uses regression verification only).",
    )
    parser.add_argument("--release-id", default="NOVA-M21-LOCAL-001")
    args = parser.parse_args(argv)

    ci_gap = assess_ci_gap()
    _write("ci_cd_gap_assessment.json", ci_gap)

    env = validate_all()
    _write("environment_configuration_validation.json", env)

    pp = validate_dependencies()
    _write("power_platform_solution_validation.json", pp)

    interfaces = validate_compatibility()
    _write("interface_compatibility_report.json", interfaces)

    package = build_package_zip()
    package_verify = verify_package_contents(package)
    _write("m365_agent_package_build.json", {**package, "content_verification": package_verify})

    manifest = build_release_manifest(release_id=args.release_id, intended_environment="test")
    manifest_val = validate_manifest(manifest)
    _write("release_manifest.json", manifest)
    _write("artefact_integrity_report.json", manifest_val)

    gate_payload = evaluate_gates(release_id=args.release_id, run_full_validate=args.run_full_validate)
    _write("delivery_gate_results.json", gate_payload)
    readiness = {
        "release_id": args.release_id,
        "local_software_release_ready": gate_payload["gates"]["E_local_release_readiness"]["passed"],
        "production_deployment_authorized": False,
        "github_ci_executed_remotely": False,
        "build_basis": manifest.get("build_basis"),
        "source_commit": manifest.get("source_commit"),
        "working_tree_dirty": manifest.get("working_tree_dirty"),
        "gates": gate_payload["gates"],
    }
    _write("release_readiness_assessment.json", readiness)

    gate_results = {
        "A": gate_payload["gates"].get("A_repository_integrity", {}).get("passed"),
        "B": gate_payload["gates"].get("B_local_security_assurance", {}).get("passed"),
        "C": gate_payload["gates"].get("C_local_agent_evaluation", {}).get("passed"),
        "D": gate_payload["gates"].get("D_release_artefact_integrity", {}).get("passed"),
        "E": gate_payload["gates"].get("E_local_release_readiness", {}).get("passed"),
        "F": False,
    }

    promotion = assess_promotion(
        transition="test_to_uat",
        release_id=args.release_id,
        manifest=manifest,
        gate_results=gate_results,
        approvals=[],
    )
    _write("promotion_decision_test_to_uat.json", promotion)

    rollback = plan_rollback(manifest=manifest)
    _write("rollback_plan.json", rollback)

    _write("delivery_security_assessment.json", {
        "workflow_permissions_minimised": True,
        "pull_request_target_for_untrusted_code": False,
        "long_lived_cloud_credentials_committed": False,
        "github_oidc_federation": "planned_not_configured",
        "signing_and_attestation": "planned_not_implemented",
        "dependency_vulnerability_scan_performed": False,
    })

    failures: list[str] = []
    if not env["all_valid"]:
        failures.append("ENV_CONTRACTS")
    if not env.get("production_fail_closed"):
        failures.append("PRODUCTION_FAIL_OPEN")
    if not pp["passed"]:
        failures.append("POWER_PLATFORM_INVENTORY")
    if not interfaces["passed"]:
        failures.append("INTERFACE_COMPAT")
    if not manifest_val["valid"]:
        failures.append("MANIFEST_INTEGRITY")
    if not package.get("built") or not package_verify.get("passed"):
        failures.append("AGENT_PACKAGE")
    if not gate_payload["gates"]["E_local_release_readiness"]["passed"]:
        failures.append("DELIVERY_GATE_E")

    if failures:
        _write(
            "release_integrity_failure_report.json",
            {"failed": True, "reasons": failures, "diagnostic_artefacts_written": True},
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())