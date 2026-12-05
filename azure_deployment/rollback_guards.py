"""Container Apps revision rollback guards."""

from __future__ import annotations

from typing import Any

INSECURE_IMAGE_MARKERS = (
    "containerapps-helloworld",
    ":latest",
    "mcr.microsoft.com/azuredocs",
)
PLACEHOLDER_REVISION_MARKERS = ("helloworld", "placeholder", "unversioned")


def evaluate_rollback_guards(
    *,
    container_app_name: str,
    target_revision_name: str,
    target_revision_image: str,
    easy_auth_enabled_on_target: bool,
    deployment_id: str,
    mock_current_revision: dict[str, Any] | None = None,
) -> dict[str, Any]:
    failures: list[str] = []
    if not container_app_name.startswith("ca-nova-m28-"):
        failures.append("CONTAINER_APP_NAME_GUARD_FAILED")
    if not target_revision_name:
        failures.append("TARGET_REVISION_REQUIRED")
    if any(marker in target_revision_image.lower() for marker in INSECURE_IMAGE_MARKERS):
        failures.append("INSECURE_PLACEHOLDER_IMAGE")
    if any(marker in target_revision_name.lower() for marker in PLACEHOLDER_REVISION_MARKERS):
        failures.append("PLACEHOLDER_REVISION_BLOCKED")
    if not easy_auth_enabled_on_target:
        failures.append("EASY_AUTH_NOT_ENABLED_ON_TARGET_REVISION")
    if not deployment_id.startswith("DEPLOY-"):
        failures.append("INVALID_DEPLOYMENT_ID")

    if mock_current_revision:
        current_image = str(mock_current_revision.get("image", ""))
        if "nova-agent-workload" not in current_image and "azurecr.io" not in current_image:
            failures.append("CURRENT_REVISION_NOT_NOVA_WORKLOAD")

    return {
        "milestone": "M27",
        "synthetic": True,
        "failures": failures,
        "rollback_permitted": not failures,
        "target_revision_name": target_revision_name,
        "target_revision_image": target_revision_image,
        "easy_auth_enabled_on_target": easy_auth_enabled_on_target,
    }