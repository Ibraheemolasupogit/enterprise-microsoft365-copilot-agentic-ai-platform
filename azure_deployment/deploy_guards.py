"""Fail-closed deployment guards for M27 provisioning scripts."""

from __future__ import annotations

import re
import os
from typing import Any

from azure_deployment.deployment_authorisation import (
    evaluate_deployment_authorisation,
    live_mutations_requested,
)

PROGRAMME_TAG = "enterprise-microsoft365-copilot-agentic-ai-platform"
DEPLOYMENT_ID_PATTERN = re.compile(r"^DEPLOY-[A-Z0-9][A-Z0-9\-]{3,64}$")
RG_PATTERN = re.compile(r"^rg-nova-m28-[a-z0-9\-]+-[a-z0-9]+$")
SUBSCRIPTION_GUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
ALLOWED_REGIONS = frozenset({"uksouth", "ukwest", "westeurope"})


def expected_resource_group(environment_name: str, region: str) -> str:
    return f"rg-nova-m28-{environment_name}-{region}"


def evaluate_deploy_guards(
    *,
    mode: str,
    subscription_id: str,
    region: str,
    environment_name: str,
    deployment_id: str,
    provisioning_authorised: bool,
    resource_group: str | None = None,
    expected_tags: dict[str, str] | None = None,
    deployment_started_at_utc: str | None = None,
    deployment_expires_at_utc: str | None = None,
) -> dict[str, Any]:
    """Validate deployment preconditions without Azure mutations."""
    failures: list[str] = []
    rg = resource_group or expected_resource_group(environment_name, region)
    tags = expected_tags or {
        "programme": PROGRAMME_TAG,
        "deployment_id": deployment_id,
        "teardown_planned": "M28",
    }

    allowed_modes = {
        "preview",
        "foundation",
        "publish-image",
        "deploy-app",
        "validate",
        "rollback",
        "teardown",
    }
    if mode not in allowed_modes:
        failures.append("INVALID_DEPLOY_MODE")
    mutating_modes = {"foundation", "publish-image", "deploy-app", "rollback", "teardown"}
    if mode in mutating_modes and not provisioning_authorised:
        failures.append("PROVISIONING_NOT_AUTHORISED")
    if subscription_id == "00000000-0000-0000-0000-000000000000" or not SUBSCRIPTION_GUID.match(subscription_id):
        failures.append("SUBSCRIPTION_GUARD_FAILED")
    if region not in ALLOWED_REGIONS:
        failures.append("REGION_NOT_ALLOWLISTED")
    if not DEPLOYMENT_ID_PATTERN.match(deployment_id):
        failures.append("INVALID_DEPLOYMENT_ID")
    if not RG_PATTERN.match(rg):
        failures.append("RESOURCE_GROUP_PATTERN_MISMATCH")
    if not re.fullmatch(r"[a-z0-9\-]{2,32}", environment_name):
        failures.append("INVALID_ENVIRONMENT_NAME")
    if tags.get("programme") != PROGRAMME_TAG:
        failures.append("OWNERSHIP_TAG_MISMATCH")
    if tags.get("deployment_id") != deployment_id:
        failures.append("DEPLOYMENT_ID_TAG_MISMATCH")

    started = deployment_started_at_utc or os.environ.get("NOVA_DEPLOYMENT_STARTED_AT")
    expires = deployment_expires_at_utc or os.environ.get("NOVA_DEPLOYMENT_EXPIRES_AT")
    enforce_window = os.environ.get("NOVA_ENFORCE_DEPLOYMENT_WINDOW") == "1"
    live = live_mutations_requested()
    window = evaluate_deployment_authorisation(
        mode=mode,
        started_at_utc=started,
        expires_at_utc=expires,
        live_mutations=live,
        enforce_window=enforce_window,
    )
    if window.get("deployment_window_enforced"):
        failures.extend(window.get("failures") or [])

    return {
        "milestone": "M28",
        "synthetic": True,
        "mode": mode,
        "resource_group": rg,
        "failures": failures,
        "mutating": mode in mutating_modes,
        "cloud_mutation_permitted": mode in mutating_modes and not failures and provisioning_authorised,
        "expected_tags": tags,
        "deployment_authorisation": window,
    }


def validate_stage1_parameters(
    *,
    deployment_id: str,
    environment_name: str,
) -> list[str]:
    failures: list[str] = []
    if not DEPLOYMENT_ID_PATTERN.match(deployment_id):
        failures.append("INVALID_DEPLOYMENT_ID")
    if not re.fullmatch(r"[a-z0-9\-]{2,32}", environment_name):
        failures.append("INVALID_ENVIRONMENT_NAME")
    return failures