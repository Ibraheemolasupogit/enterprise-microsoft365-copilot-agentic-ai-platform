"""M25 deployment preflight gate — assessment only; fail-closed cloud authorisation."""

from __future__ import annotations

from typing import Any

from azure_deployment.architecture import build_target_architecture
from azure_deployment.checks import (
    check_authorisation_fail_closed,
    check_dependency_pins,
    check_m2_and_m4_invariants,
    check_m24_portfolio_gate_intact,
    check_readme_m24_intact,
    check_required_documents,
)
from azure_deployment.cost import build_cost_assessment
from azure_deployment.gaps import build_production_gap_register
from azure_deployment.preflight import run_preflight
from azure_deployment.security_model import build_security_model
from azure_deployment.teardown import build_teardown_plan
from azure_deployment.validation_plan import build_validation_plan


def _build_provisioning_readiness(preflight: dict[str, Any]) -> dict[str, Any]:
    pending_verification: list[dict[str, Any]] = []
    provisioning_blockers: list[str] = []

    quotas = preflight.get("quotas") or {}
    if not quotas.get("uksouth_quota_api_verified"):
        pending_verification.append(
            {
                "id": "PEND-QUOTA-UKSOUTH",
                "topic": "regional_quota_and_capacity",
                "status": "unresolved",
                "reason": quotas.get("verification_failure_reason") or "quota_api_not_verified",
            }
        )
        provisioning_blockers.append("REGIONAL_QUOTA_HEADROOM_UNVERIFIED")
    elif not quotas.get("capacity_available_for_nova_managed_environment", False):
        provisioning_blockers.append("REGIONAL_MANAGED_ENVIRONMENT_HEADROOM_ZERO")

    permissions = preflight.get("permissions") or {}
    if not permissions.get("deployment_write_permissions_evidenced"):
        pending_verification.append(
            {
                "id": "PEND-DEPLOY-WRITE",
                "topic": "deployment_write_validation",
                "status": "unresolved",
                "reason": "M26 Bicep what-if or controlled create required; list APIs are insufficient",
            }
        )
        provisioning_blockers.append("DEPLOYMENT_WRITE_NOT_EVIDENCED")

    if permissions.get("deployment_read_list_permissions_verified"):
        pending_verification.append(
            {
                "id": "NOTE-LIST-APIS",
                "topic": "permission_evidence_class",
                "status": "informational",
                "reason": "Read/list success is not proof of available deployment capacity",
            }
        )

    container_apps = preflight.get("container_apps_regional") or {}
    if container_apps.get("uksouth_container_apps_available"):
        pending_verification.append(
            {
                "id": "NOTE-PROVIDER-META",
                "topic": "regional_service_availability",
                "status": "informational",
                "reason": "Provider metadata confirms service presence, not quota headroom or deploy success",
            }
        )

    provisioning_blockers.append("HUMAN_CLOUD_PROVISIONING_NOT_AUTHORISED")
    provisioning_blockers.append("CLOUD_PROVISIONING_NOT_AUTHORISED")

    technical_blockers = [
        b
        for b in provisioning_blockers
        if b
        not in {
            "HUMAN_CLOUD_PROVISIONING_NOT_AUTHORISED",
            "CLOUD_PROVISIONING_NOT_AUTHORISED",
        }
    ]

    return {
        "cloud_provisioning_readiness": len(technical_blockers) == 0,
        "provisioning_readiness_established": len(technical_blockers) == 0,
        "provisioning_readiness_blockers": provisioning_blockers,
        "pending_verification_register": pending_verification,
        "human_provisioning_authorisation": False,
    }


def evaluate_deployment_preflight_gate(
    *,
    preflight: dict[str, Any] | None = None,
    skip_live_preflight: bool = False,
) -> dict[str, Any]:
    failures: list[str] = []
    failures.extend(check_m24_portfolio_gate_intact())
    failures.extend(check_m2_and_m4_invariants())
    failures.extend(check_dependency_pins())
    failures.extend(check_readme_m24_intact())

    doc_failures = check_required_documents()
    failures.extend(doc_failures)

    if skip_live_preflight:
        preflight = preflight or {
            "milestone": "M25",
            "synthetic": True,
            "read_only_preflight": True,
            "azure_cli": {"available": False},
            "authentication_verified": False,
            "subscription_access_verified": False,
            "regional_service_availability_verified": False,
            "regional_quota_and_capacity_verified": False,
            "regional_deployment_feasibility_established": False,
            "regional_feasibility_evidence_live": False,
            "required_provider_status_established": False,
            "permissions": {"deployment_write_permissions_evidenced": False},
            "quotas": {"uksouth_quota_api_verified": False},
            "blockers": ["LIVE_PREFLIGHT_SKIPPED"],
        }
    elif preflight is None:
        preflight = run_preflight()

    gaps = build_production_gap_register()
    cost = build_cost_assessment(preflight=preflight)
    security = build_security_model()
    validation = build_validation_plan()
    teardown = build_teardown_plan()
    architecture = build_target_architecture()
    provisioning = _build_provisioning_readiness(preflight)

    m25_assessment_blockers = list(preflight.get("blockers") or [])
    unresolved_blockers = sorted(
        set(m25_assessment_blockers + provisioning["provisioning_readiness_blockers"]),
    )

    if not cost.get("fits_budget_guidance", {}).get("one_hour_likely_within_target"):
        unresolved_blockers.append("ONE_HOUR_COST_CEILING_UNCERTAIN")
    if gaps["summary"]["dockerfile_present"]:
        unresolved_blockers.append("DOCKERFILE_UNEXPECTEDLY_PRESENT")

    local_assessment_complete = len(doc_failures) == 0 and gaps["summary"]["adapt_required_count"] >= 1

    criteria = {
        "m25_assessment_completion": local_assessment_complete and not failures,
        "live_subscription_verification": bool(preflight.get("authentication_verified"))
        and bool(preflight.get("subscription_access_verified")),
        "regional_service_availability": bool(preflight.get("regional_service_availability_verified")),
        "regional_quota_and_capacity_verification": bool(preflight.get("regional_quota_and_capacity_verified")),
        "deployment_permission_read_list_evidence": bool(
            (preflight.get("permissions") or {}).get("deployment_read_list_permissions_verified")
        ),
        "deployment_permission_write_evidence": bool(
            (preflight.get("permissions") or {}).get("deployment_write_permissions_evidenced")
        ),
        "cloud_provisioning_readiness": provisioning["cloud_provisioning_readiness"],
        "human_provisioning_authorisation": False,
        "native_production_deployment_authorisation": False,
        # Legacy acceptance keys
        "local_architectural_assessment_complete": local_assessment_complete,
        "azure_cli_available": bool(preflight.get("azure_cli", {}).get("available")),
        "azure_authentication_verified": bool(preflight.get("authentication_verified")),
        "subscription_access_verified": bool(preflight.get("subscription_access_verified")),
        "required_provider_status_established": bool(preflight.get("required_provider_status_established")),
        "regional_deployment_feasibility_established": bool(
            preflight.get("regional_service_availability_verified")
        ),
        "cost_assessment_complete": True,
        "deployment_security_requirements_identified": bool(security.get("azure_controls_required_before_m27")),
        "teardown_design_complete": bool(teardown.get("ordered_cleanup")),
    }

    mandatory_local = [
        "local_architectural_assessment_complete",
        "cost_assessment_complete",
        "deployment_security_requirements_identified",
        "teardown_design_complete",
    ]
    for key in mandatory_local:
        if not criteria[key]:
            failures.append(f"M25_CRITERION_FAILED:{key}")

    assessment_complete = not failures

    payload: dict[str, Any] = {
        "milestone": "M25",
        "synthetic": True,
        "disclaimer": (
            "Passing the M25 assessment gate confirms local architectural assessment and read-only "
            "preflight only. It does not establish cloud provisioning readiness, authorise spend, or "
            "authorise native production deployment."
        ),
        "m25_deployment_preflight_gate_passed": assessment_complete,
        "m25_assessment_complete": assessment_complete,
        "failures": failures,
        "m25_assessment_blockers": m25_assessment_blockers,
        "unresolved_deployment_blockers": unresolved_blockers,
        "acceptance_criteria": criteria,
        "provisioning_readiness": provisioning,
        "cloud_provisioning_readiness": provisioning["cloud_provisioning_readiness"],
        "cloud_provisioning_authorised": False,
        "native_production_deployment_authorised": False,
        "m24_historical_completion_preserved": True,
        "programme_milestones_local_complete": 24,
        "preflight_summary": {
            "authentication_verified": preflight.get("authentication_verified"),
            "subscription_access_verified": preflight.get("subscription_access_verified"),
            "offline_only": preflight.get("offline_architectural_assessment_only", False),
            "regional_service_availability_live": preflight.get("regional_service_availability_verified"),
            "regional_quota_verified": preflight.get("regional_quota_and_capacity_verified"),
            "active_subscription_name": (preflight.get("account") or {}).get("subscription_name"),
        },
        "artefacts": {
            "production_gap_register": gaps,
            "cost_finops_assessment": cost,
            "target_architecture": architecture,
            "cloud_security_model": security,
            "validation_and_rollback_plan": validation,
            "teardown_plan": teardown,
        },
        "sanitised_preflight": preflight,
    }

    failures.extend(check_authorisation_fail_closed(payload))
    payload["m25_deployment_preflight_gate_passed"] = not failures
    payload["failures"] = failures
    payload["m25_assessment_complete"] = not failures
    payload["acceptance_criteria"]["m25_assessment_completion"] = not failures
    return payload