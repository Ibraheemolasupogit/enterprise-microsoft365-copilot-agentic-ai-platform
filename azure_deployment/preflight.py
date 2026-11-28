"""Read-only Azure subscription preflight — never mutates Azure state."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from typing import Any

from azure_deployment.data_loader import load_json
from azure_deployment.paths import DATA_DIR

_PREFERRED_SLUG = "uksouth"
_UK_SOUTH_DISPLAY = "UK South"
_QUOTA_API_VERSION = "2024-03-01"


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sanitize_id(raw: str | None) -> str | None:
    if not raw:
        return None
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return f"SANITISED-{digest}"


def _redact_sensitive_text(text: str) -> str:
    redacted = re.sub(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        "SANITISED-UUID",
        text,
        flags=re.I,
    )
    redacted = re.sub(r"\b[\w.+-]+@[\w.-]+\.\w+\b", "SANITISED-EMAIL", redacted)
    redacted = re.sub(r"\b[\w.-]+\.onmicrosoft\.com\b", "SANITISED-TENANT-DOMAIN", redacted, flags=re.I)
    return redacted[:400]


def _run_az(args: list[str], timeout: int = 90) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["az", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def _subscription_id_ephemeral() -> tuple[str | None, str | None]:
    """Returns (id, sanitised_error). Never persist raw id in evidence artefacts."""
    code, out, err = _run_az(["account", "show", "--query", "id", "-o", "tsv"])
    if code != 0:
        return None, _redact_sensitive_text(err or out)
    sub = out.strip()
    return (sub if sub else None), None


def _az_version() -> dict[str, Any]:
    if not shutil.which("az"):
        return {"available": False, "version": None, "error": "azure_cli_not_in_path"}
    code, out, err = _run_az(["version", "-o", "json"])
    if code != 0:
        return {"available": True, "version": None, "error": _redact_sensitive_text(err or out)}
    try:
        payload = json.loads(out)
        return {
            "available": True,
            "version": payload.get("azure-cli"),
            "extensions": list((payload.get("extensions") or {}).keys()),
        }
    except json.JSONDecodeError:
        return {"available": True, "version": None, "parse_error": True}


def _account_context() -> dict[str, Any]:
    code, out, err = _run_az(["account", "show", "-o", "json"])
    if code != 0:
        return {
            "authenticated": False,
            "error_class": "account_show_failed",
            "detail_sanitised": _redact_sensitive_text(err or out),
        }
    data = json.loads(out)
    tenant_name = data.get("tenantName") or data.get("tenantDisplayName")
    return {
        "authenticated": True,
        "subscription_id_sanitised": _sanitize_id(data.get("id")),
        "subscription_name": data.get("name"),
        "subscription_state": data.get("state"),
        "tenant_id_sanitised": _sanitize_id(data.get("tenantId")),
        "tenant_display_name": tenant_name if tenant_name and "@" not in str(tenant_name) else "SANITISED",
        "user_type": data.get("user", {}).get("type"),
        "user_name_sanitised": _sanitize_id(data.get("user", {}).get("name")),
        "environment_name": data.get("environmentName"),
        "is_default_subscription": bool(data.get("isDefault")),
    }


def _subscription_list() -> dict[str, Any]:
    code, out, err = _run_az(
        ["account", "list", "-o", "json", "--query", "[].{name:name,state:state,id:id}"],
    )
    if code != 0:
        return {"accessible_count": None, "error": _redact_sensitive_text(err or out)}
    rows = json.loads(out or "[]")
    return {
        "accessible_count": len(rows),
        "subscriptions": [
            {
                "name": row.get("name"),
                "state": row.get("state"),
                "id_sanitised": _sanitize_id(row.get("id")),
            }
            for row in rows
        ],
    }


def _regions_for_subscription() -> dict[str, Any]:
    code, out, err = _run_az(
        ["account", "list-locations", "-o", "json", "--query", "[?name=='uksouth'].{name:name,displayName:displayName}"],
    )
    if code != 0:
        return {"subscription_location_listing_succeeded": False, "error": _redact_sensitive_text(err or out)}
    uksouth_meta = json.loads(out or "[]")
    uksouth_listed = len(uksouth_meta) > 0
    return {
        "subscription_location_listing_succeeded": True,
        "uksouth_listed": uksouth_listed,
        "uksouth_display_name": uksouth_meta[0].get("displayName") if uksouth_meta else None,
        "evidence_source": "az_account_list_locations",
        "proof_class": "subscription_location_catalogue_only",
    }


def _container_apps_uksouth() -> dict[str, Any]:
    code, out, err = _run_az(["provider", "show", "-n", "Microsoft.App", "-o", "json"])
    if code != 0:
        return {"queried": False, "error": _redact_sensitive_text(err or out)}
    data = json.loads(out)
    resource_types = data.get("resourceTypes") or []
    container = next((t for t in resource_types if t.get("resourceType") == "containerApps"), None)
    if not container:
        return {"queried": False, "error": "containerApps_resource_type_not_found"}
    locations = container.get("locations") or []
    if locations and isinstance(locations[0], list):
        locations = locations[0]
    uksouth_available = _UK_SOUTH_DISPLAY in locations
    return {
        "queried": True,
        "registration_state": data.get("registrationState"),
        "container_apps_region_count": len(locations),
        "uksouth_container_apps_available": uksouth_available,
        "evidence_source": "az_provider_show_microsoft_app",
        "proof_class": "provider_metadata_not_capacity_proof",
    }


def _quota_uksouth_read_only() -> dict[str, Any]:
    subscription_id, sub_err = _subscription_id_ephemeral()
    if not subscription_id:
        return {
            "uksouth_quota_api_verified": False,
            "verification_failure_reason": sub_err or "subscription_id_unavailable",
            "api_attempted": False,
        }

    url = (
        f"https://management.azure.com/subscriptions/{subscription_id}"
        f"/providers/Microsoft.App/locations/uksouth/usages?api-version={_QUOTA_API_VERSION}"
    )
    code, out, err = _run_az(["rest", "--method", "get", "--url", url])
    if code != 0:
        return {
            "uksouth_quota_api_verified": False,
            "verification_failure_reason": _redact_sensitive_text(err or out or "rest_get_failed"),
            "api_attempted": True,
            "api_version": _QUOTA_API_VERSION,
        }

    payload = json.loads(out or "{}")
    meters: list[dict[str, Any]] = []
    for row in payload.get("value") or []:
        name = (row.get("name") or {}).get("value")
        limit = row.get("limit")
        current = row.get("currentValue")
        headroom = None
        if isinstance(limit, (int, float)) and isinstance(current, (int, float)):
            headroom = limit - current
        meters.append(
            {
                "meter": name,
                "limit": limit,
                "current_value": current,
                "headroom": headroom,
            }
        )

    managed = next((m for m in meters if m.get("meter") == "ManagedEnvironmentCount"), None)
    managed_env_headroom = managed.get("headroom") if managed else None

    return {
        "uksouth_quota_api_verified": True,
        "api_attempted": True,
        "api_version": _QUOTA_API_VERSION,
        "api_path_pattern": "subscriptions/{subscriptionId}/providers/Microsoft.App/locations/uksouth/usages",
        "meters_sanitised": meters,
        "managed_environment_count_headroom": managed_env_headroom,
        "capacity_available_for_nova_managed_environment": (
            managed_env_headroom is not None and managed_env_headroom > 0
        ),
        "proof_class": "subscription_regional_usage_limits_read_only",
        "note": "Usage meters are not a substitute for what-if deployment validation",
    }


def _provider_registration_snapshot() -> dict[str, Any]:
    providers = load_json(DATA_DIR / "resource_providers.json")["providers_to_assess_read_only"]
    assessed: dict[str, str] = {}
    errors: list[str] = []
    for namespace in providers:
        code, out, err = _run_az(
            ["provider", "show", "-n", namespace, "-o", "json", "--query", "registrationState"],
        )
        if code != 0:
            assessed[namespace] = "query_failed"
            errors.append(f"{namespace}: {_redact_sensitive_text(err or out)[:80]}")
            continue
        state = json.loads(out or '"unknown"')
        assessed[namespace] = state if isinstance(state, str) else str(state)
    unregistered = [p for p, state in assessed.items() if state not in {"Registered", "Registering"}]
    return {
        "established": True,
        "providers": assessed,
        "unregistered_providers": unregistered,
        "query_errors": errors,
        "policy": "observe_only_never_register",
        "evidence_source": "az_provider_show_per_namespace",
    }


def _resource_group_discovery() -> dict[str, Any]:
    code, out, err = _run_az(
        [
            "group",
            "list",
            "-o",
            "json",
            "--query",
            "[?starts_with(name, 'rg-nova-m28') || starts_with(name, 'nova-m28')].{name:name,location:location}",
        ],
    )
    if code != 0:
        return {"queried": False, "error": _redact_sensitive_text(err or out)}
    groups = json.loads(out or "[]")
    return {
        "queried": True,
        "matching_deployment_resource_groups": [{"name": g["name"], "location": g["location"]} for g in groups],
        "pre_existing_collision_risk": len(groups) > 0,
    }


def _permissions_snapshot() -> dict[str, Any]:
    rg_code, rg_out, rg_err = _run_az(["group", "list", "--query", "length(@)", "-o", "tsv"])
    ca_code, ca_out, ca_err = _run_az(["containerapp", "list", "--query", "length(@)", "-o", "tsv"])
    role_code, role_out, role_err = _run_az(
        ["role", "assignment", "list", "--query", "[].roleDefinitionName", "-o", "json"],
    )
    role_names: list[str] = []
    if role_code == 0:
        role_names = json.loads(role_out or "[]")
    read_list_ok = ca_code == 0 and rg_code == 0
    return {
        "resource_group_list_succeeded": rg_code == 0,
        "accessible_resource_group_count": int(rg_out) if rg_code == 0 and str(rg_out).isdigit() else None,
        "container_apps_list_succeeded": ca_code == 0,
        "existing_container_app_count": int(ca_out) if ca_code == 0 and str(ca_out).strip().isdigit() else None,
        "role_assignments_visible_to_principal": role_names,
        "deployment_read_list_permissions_verified": read_list_ok,
        "deployment_write_permissions_evidenced": False,
        "elevated_roles_detected": [r for r in role_names if r in {"Owner", "Contributor", "User Access Administrator"}],
        "note": "Read-only list APIs do not prove deploy/write capacity or RBAC at scoped resource group",
        "proof_class": "read_list_only_not_write_proof",
        "errors_sanitised": _redact_sensitive_text((rg_err or "") + (ca_err or "") + (role_err or "")) or None,
        # Deprecated alias — retained for transitional readers only
        "deployment_permissions_established": read_list_ok,
    }


def _cost_management_snapshot() -> dict[str, Any]:
    code, out, err = _run_az(["consumption", "budget", "list", "-o", "json"])
    if code != 0:
        return {
            "budget_query_performed": False,
            "error_sanitised": _redact_sensitive_text(err or out),
            "budget_creation_authorised_m25": False,
        }
    budgets = json.loads(out or "[]")
    summary = []
    for row in budgets:
        current_spend = row.get("currentSpend") or {}
        spend_unit = current_spend.get("unit")
        summary.append(
            {
                "name": row.get("name"),
                "amount": row.get("amount"),
                "category": row.get("category"),
                "time_grain": row.get("timeGrain"),
                "current_spend_amount": current_spend.get("amount"),
                "current_spend_currency": spend_unit,
                "scope_class": "subscription_cost_budget",
                "scope_identifiers_stored": False,
                "notification_thresholds_configured": bool(row.get("notifications")),
                "contact_details_stored": False,
            }
        )
    return {
        "budget_query_performed": True,
        "existing_budget_count": len(summary),
        "budgets_sanitised_summary": summary,
        "budget_creation_or_mutation_authorised_m25": False,
        "nova_incremental_deployment_budget_gbp_engineering_target": 5.0,
        "existing_budget_vs_nova_deployment": (
            "Existing subscription budgets govern whole-subscription spend alerts; "
            "they are separate from the incremental NOVA portfolio deployment estimate"
        ),
        "note": "Budget alerts are not hard spending caps",
    }


def run_preflight() -> dict[str, Any]:
    """Collect sanitised preflight evidence. Does not authenticate or create resources."""
    cli = _az_version()
    profile = load_json(DATA_DIR / "deployment_profile.json")
    preferred = profile.get("preferred_region", _PREFERRED_SLUG)

    evidence: dict[str, Any] = {
        "milestone": "M25",
        "synthetic": True,
        "captured_at_utc": _utc_now(),
        "read_only_preflight": True,
        "mutations_performed": [],
        "preferred_region": preferred,
        "azure_cli": cli,
        "authentication_verified": False,
        "subscription_access_verified": False,
        "regional_service_availability_verified": False,
        "regional_quota_and_capacity_verified": False,
        "required_provider_status_established": False,
        "blockers": [],
    }

    if not cli.get("available"):
        evidence["blockers"].append("AZURE_CLI_UNAVAILABLE")
        evidence["offline_architectural_assessment_only"] = True
        return evidence

    account = _account_context()
    evidence["account"] = account
    if account.get("authenticated"):
        evidence["authentication_verified"] = True
        evidence["subscription_access_verified"] = account.get("subscription_state") == "Enabled"
        if account.get("subscription_state") != "Enabled":
            evidence["blockers"].append("SUBSCRIPTION_NOT_ENABLED")
    else:
        evidence["blockers"].append("AZURE_AUTHENTICATION_UNAVAILABLE")
        evidence["offline_architectural_assessment_only"] = True
        return evidence

    evidence["offline_architectural_assessment_only"] = False
    evidence["subscription_list"] = _subscription_list()

    regions = _regions_for_subscription()
    evidence["regions"] = regions
    container_apps = _container_apps_uksouth()
    evidence["container_apps_regional"] = container_apps

    evidence["regional_service_availability_verified"] = bool(
        regions.get("uksouth_listed")
        and container_apps.get("uksouth_container_apps_available")
    )
    # Legacy field — same as service availability, not capacity
    evidence["regional_deployment_feasibility_established"] = evidence["regional_service_availability_verified"]
    evidence["regional_feasibility_evidence_live"] = evidence["regional_service_availability_verified"]

    if not regions.get("uksouth_listed"):
        evidence["blockers"].append("PREFERRED_REGION_UKSOUTH_NOT_IN_SUBSCRIPTION_LOCATIONS")
    if container_apps.get("queried") and not container_apps.get("uksouth_container_apps_available"):
        evidence["blockers"].append("CONTAINER_APPS_NOT_AVAILABLE_UK_SOUTH")

    providers = _provider_registration_snapshot()
    evidence["resource_providers"] = providers
    evidence["required_provider_status_established"] = bool(providers.get("established"))
    if providers.get("unregistered_providers"):
        evidence["blockers"].append("UNREGISTERED_RESOURCE_PROVIDERS")

    evidence["resource_groups"] = _resource_group_discovery()
    evidence["permissions"] = _permissions_snapshot()
    evidence["cost_management"] = _cost_management_snapshot()
    evidence["quotas"] = _quota_uksouth_read_only()

    evidence["regional_quota_and_capacity_verified"] = bool(
        evidence["quotas"].get("uksouth_quota_api_verified")
        and evidence["quotas"].get("capacity_available_for_nova_managed_environment") is not False
    )

    if not evidence["quotas"].get("uksouth_quota_api_verified"):
        evidence["blockers"].append("REGIONAL_QUOTA_API_UNVERIFIED")
    elif not evidence["quotas"].get("capacity_available_for_nova_managed_environment"):
        evidence["blockers"].append("REGIONAL_MANAGED_ENVIRONMENT_HEADROOM_ZERO")

    if not evidence["permissions"].get("deployment_write_permissions_evidenced"):
        evidence["blockers"].append("DEPLOYMENT_WRITE_NOT_EVIDENCED")

    return evidence