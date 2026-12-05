"""M26 implementation assurance gate — local validation only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from azure_deployment.bicep_validate import validate_bicep_offline
from azure_deployment.container_validate import validate_python_runtime_smoke
from azure_deployment.gate import evaluate_deployment_preflight_gate
from extensions.paths import REPO_ROOT

M26_REQUIRED = [
    "Dockerfile",
    ".dockerignore",
    "container/runtime.py",
    "infrastructure/bicep/main.bicep",
    "infrastructure/bicep/stage1-foundation.bicep",
    "infrastructure/bicep/stage2-application.bicep",
    "docs/azure/m27-two-stage-deployment.md",
    "docs/azure/m27-entra-easy-auth-procedure.md",
    "azure_deployment/deploy_guards.py",
    "azure_deployment/rollback_guards.py",
    "extensions/custom_app/cloud_auth.py",
    "extensions/custom_app/agent_bridge.py",
    "extensions/custom_app/enterprise_ui.py",
    "docs/architecture/decisions/ADR-036-cloud-authentication-and-container-runtime.md",
    "docs/azure/m26-screenshot-evidence-guide.md",
    "scripts/container-build.sh",
    "scripts/azure-deploy.sh",
    "scripts/azure-teardown.sh",
    "scripts/m26-container-runtime-assurance.sh",
    ".github/workflows/azure-deploy.yml",
    "tests/test_m26_cloud_auth.py",
    "tests/test_m26_completion_audit.py",
]


def _security_scan_summary() -> dict[str, Any]:
    summary: dict[str, Any] = {
        "gitleaks_working_tree": {"available": False},
        "trivy_image_high_critical": {"available": False},
        "syft_sbom": {"available": False},
    }
    scan_path = REPO_ROOT / "azure_deployment/output/m26_security_scan_summary.json"
    if scan_path.is_file():
        import json

        loaded = json.loads(scan_path.read_text(encoding="utf-8"))
        summary.update(loaded)
    return summary


def _artefact_check() -> list[str]:
    failures: list[str] = []
    for rel in M26_REQUIRED:
        if not (REPO_ROOT / rel).is_file():
            failures.append(f"MISSING_ARTEFACT:{rel}")
    return failures


def evaluate_m26_assurance_gate(
    *,
    skip_docker_build: bool = False,
    skip_live_preflight: bool = True,
) -> dict[str, Any]:
    failures = _artefact_check()
    bicep = validate_bicep_offline()
    if bicep.get("available") and not bicep.get("compiled"):
        failures.append("BICEP_COMPILE_FAILED")

    runtime_smoke = validate_python_runtime_smoke()
    if runtime_smoke.get("health_status") != 200:
        failures.append("HEALTHZ_SMOKE_FAILED")
    if not runtime_smoke.get("cloud_fixture_rejected"):
        failures.append("CLOUD_FIXTURE_REJECTION_FAILED")

    runtime_evidence_path = REPO_ROOT / "azure_deployment/output/m26_container_runtime_evidence.json"
    container_result: dict[str, Any] = {"skipped": True}
    if runtime_evidence_path.is_file():
        import json

        runtime_evidence = json.loads(runtime_evidence_path.read_text(encoding="utf-8"))
        container_result = {
            "skipped": False,
            "source": "m26_container_runtime_evidence.json",
            "image_build_succeeded": True,
            "local_smoke_passed": bool(runtime_evidence.get("container_runtime_assurance_passed")),
            "docker_available": True,
            "checks": runtime_evidence.get("checks"),
        }
        if not container_result["local_smoke_passed"]:
            failures.append("CONTAINER_RUNTIME_ASSURANCE_FAILED")
    elif not skip_docker_build:
        from azure_deployment.container_validate import validate_container_offline

        container_result = validate_container_offline()
        if container_result.get("docker_available") and not container_result.get("local_smoke_passed"):
            failures.append("CONTAINER_LOCAL_SMOKE_FAILED")

    m25_gate = evaluate_deployment_preflight_gate(skip_live_preflight=skip_live_preflight)

    import json

    def _load_json(rel: str) -> dict[str, Any] | None:
        path = REPO_ROOT / rel
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    comparison = _load_json("azure_deployment/output/m26_security_remediation_comparison.json")
    residual = _load_json("azure_deployment/output/m26_residual_security_risk.json")
    runtime_evidence = _load_json("azure_deployment/output/m26_container_runtime_evidence.json") or {}

    after = (comparison or {}).get("after_hardened") or {}
    fixable_crit = int(after.get("fixable_unique_critical") or 0)
    fixable_high = int(after.get("fixable_unique_high") or 0)
    residual_crit = int((comparison or {}).get("residual_critical_unique") or len((residual or {}).get("residual_critical") or []))

    security_review_notes: list[str] = []
    if fixable_crit > 0:
        failures.append("FIXABLE_CRITICAL_VULNERABILITIES_PRESENT")
    if fixable_high > 0:
        failures.append("FIXABLE_HIGH_VULNERABILITIES_PRESENT")
    if residual_crit > 0:
        security_review_notes.append("RESIDUAL_CRITICAL_VULNERABILITIES_REQUIRE_HUMAN_REVIEW")

    security_deployment_accepted = fixable_crit == 0 and fixable_high == 0 and residual_crit == 0
    if comparison is not None:
        security_deployment_accepted = bool(comparison.get("security_deployment_accepted")) and security_deployment_accepted

    container_idempotency_verified = bool(runtime_evidence.get("container_idempotency_verified"))

    return {
        "milestone": "M26",
        "synthetic": True,
        "m26_implementation_gate_passed": len(failures) == 0,
        "failures": failures,
        "security_review_notes": security_review_notes,
        "acceptance_criteria": {
            "infrastructure_implementation_complete": len(_artefact_check()) == 0,
            "bicep_compilation_passed": bool(bicep.get("compiled")),
            "container_image_build_verified": bool(container_result.get("image_build_succeeded")),
            "local_container_execution_verified": bool(container_result.get("local_smoke_passed")),
            "interactive_agent_runtime_verified": runtime_smoke.get("health_status") == 200,
            "cloud_authentication_controls_implemented": runtime_smoke.get("cloud_fixture_rejected"),
            "live_entra_integration_verified": False,
            "deployment_automation_prepared": (REPO_ROOT / ".github/workflows/azure-deploy.yml").is_file(),
            "teardown_automation_prepared": (REPO_ROOT / "scripts/azure-teardown.sh").is_file(),
            "azure_write_validation_completed": False,
            "cloud_provisioning_readiness": False,
            "human_provisioning_authorisation": False,
            "actual_cloud_deployment_completed": False,
            "native_enterprise_production_deployment_authorised": False,
            "vulnerability_remediation_applied": comparison is not None,
            "fixable_high_vulnerabilities_remaining": fixable_high,
            "fixable_critical_vulnerabilities_remaining": fixable_crit,
            "residual_critical_vulnerabilities": residual_crit,
            "container_idempotency_verified": container_idempotency_verified,
            "security_deployment_accepted": security_deployment_accepted,
            "live_easy_auth_verified": False,
        },
        "security_deployment_gate_passed": security_deployment_accepted and "CONTAINER_RUNTIME_ASSURANCE_FAILED" not in failures,
        "bicep_validation": bicep,
        "security_remediation_comparison": comparison,
        "residual_security_risk": residual,
        "python_runtime_smoke": runtime_smoke,
        "container_validation": container_result,
        "m25_preflight_gate_honesty": {
            "cloud_provisioning_authorised": m25_gate.get("cloud_provisioning_authorised"),
            "native_production_deployment_authorised": m25_gate.get("native_production_deployment_authorised"),
        },
        "remaining_m27_blockers": [
            "HUMAN_CLOUD_PROVISIONING_NOT_AUTHORISED",
            "ENTRA_APP_REGISTRATION_NOT_CREATED",
            "ACR_IMAGE_PUSH_NOT_EXECUTED",
            "LIVE_AZURE_DEPLOYMENT_NOT_EXECUTED",
            "AZURE_EASY_AUTH_NOT_VALIDATED_LIVE",
        ],
        "security_scan_summary": _security_scan_summary(),
        "status_labels": {
            "m26_local_implementation": "implemented" if len(failures) == 0 else "blocked",
            "m27_cloud_deployment": "planned",
            "m28_teardown": "planned",
        },
    }