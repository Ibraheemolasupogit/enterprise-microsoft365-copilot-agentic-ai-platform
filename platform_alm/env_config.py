"""Environment configuration contracts — no real tenant secrets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from platform_alm.paths import DATA_DIR

ALLOWED_ENVIRONMENTS = ("local", "development", "test", "uat", "preproduction", "production")
FIXTURE_CREDENTIAL_MARKERS = ("FIXTURE-", "SYNTHETIC-", "SYN-")


class EnvironmentConfigError(Exception):
    pass


def load_contracts() -> dict[str, Any]:
    return json.loads((DATA_DIR / "environment_contracts.json").read_text(encoding="utf-8"))


def validate_environment(name: str, *, settings: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = settings or load_contracts().get("environments", {}).get(name)
    if not settings:
        raise EnvironmentConfigError(f"UNKNOWN_ENVIRONMENT:{name}")

    errors: list[str] = []
    if settings.get("data_classification") == "production" and name != "production":
        errors.append("PRODUCTION_DATA_CLASSIFICATION_MISMATCH")
    if name == "production":
        for key, value in (settings.get("connection_references") or {}).items():
            text = str(value)
            if any(marker in text for marker in FIXTURE_CREDENTIAL_MARKERS):
                errors.append(f"PRODUCTION_FIXTURE_CREDENTIAL:{key}")
        if not settings.get("deployment_authorization_evidence"):
            errors.append("PRODUCTION_DEPLOYMENT_EVIDENCE_UNAVAILABLE")
        if settings.get("native_platform_readiness") is not True:
            errors.append("NATIVE_PLATFORM_READINESS_MISSING")
    dev_name = settings.get("derived_from_development")
    if dev_name and name == "production":
        errors.append("DEVELOPMENT_CONFIGURATION_PROMOTED_TO_PRODUCTION")

    required = settings.get("required_settings") or []
    for req in required:
        if req not in (settings.get("settings") or {}):
            errors.append(f"MISSING_REQUIRED_SETTING:{req}")

    external = settings.get("allowed_external_endpoints") or []
    for endpoint in settings.get("agent_endpoints", {}).values():
        if endpoint not in external and not str(endpoint).startswith("http://127.0.0.1"):
            errors.append(f"UNAUTHORIZED_EXTERNAL_ENDPOINT:{endpoint}")

    return {
        "environment": name,
        "valid": not errors,
        "errors": errors,
        "synthetic": True,
    }


def validate_all() -> dict[str, Any]:
    contracts = load_contracts()
    results = {env: validate_environment(env) for env in contracts.get("environments", {})}
    non_production = {k: v for k, v in results.items() if k != "production"}
    production = results.get("production", {"valid": False})
    return {
        "environments": results,
        "all_valid": all(r["valid"] for r in non_production.values()),
        "production_fail_closed": not production.get("valid", True),
    }