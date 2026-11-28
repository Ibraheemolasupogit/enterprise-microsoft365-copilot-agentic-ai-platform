"""Production deployment gap register derived from repository inspection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from azure_deployment.paths import REPO_ROOT


def _exists(rel: str) -> bool:
    return (REPO_ROOT / rel).is_file()


def build_production_gap_register() -> dict[str, Any]:
    """Classify components: deploy_unchanged, adapt_required, reference_only."""
    gaps: list[dict[str, Any]] = []

    def add(component: str, classification: str, gap: str, remediation_milestone: str) -> None:
        gaps.append(
            {
                "component": component,
                "classification": classification,
                "gap": gap,
                "remediation_milestone": remediation_milestone,
            }
        )

    add(
        "extensions.custom_app.NovaCustomExtensionApp",
        "adapt_required",
        "Binds 127.0.0.1 by default; uses fixture Bearer tokens, not Entra JWT validation",
        "M26",
    )
    add(
        "integration.rest.NovaRestApplication",
        "adapt_required",
        "Loopback REST on 127.0.0.1 with fixture TransportAuthenticator; must not face public internet without Entra and rate limits",
        "M26",
    )
    add(
        "integration.mcp stdio transport",
        "deploy_unchanged",
        "MCP stdio remains subprocess inside application boundary; no public MCP HTTP endpoint required",
        "M27",
    )
    add(
        "multi_agent.a2a.SpecialistServerPool",
        "adapt_required",
        "Spawns ephemeral 127.0.0.1 uvicorn servers; needs in-container supervisor and no cross-replica dynamic ports",
        "M26",
    )
    add(
        "SQLite stores (power_platform, dynamics365, salesforce)",
        "adapt_required",
        "File-backed SQLite is not replica-safe; use single replica, read-only demo mode, or Azure Files with exclusive writer",
        "M26",
    )
    add(
        "extensions.custom_app.CustomAppAuthenticator",
        "reference_only",
        "Local fixture authentication simulates Entra; native Conditional Access not enforced",
        "M26",
    )
    add(
        "security_assurance.delegation signing",
        "adapt_required",
        "Ephemeral signing key script exists; cloud requires Key Vault-backed rotation and audit",
        "M26",
    )
    add(
        "enterprise_operations observability",
        "adapt_required",
        "Local JSON dashboards; Application Insights wiring not implemented",
        "M27",
    )
    add(
        "Docker / Container image",
        "adapt_required",
        "No Dockerfile in repository; image build pipeline planned M26",
        "M26",
    )
    add(
        "platform_alm Gate G",
        "reference_only",
        "Native production deployment remains blocked by design until authorised evidence",
        "M28",
    )
    add(
        "copilot / Graph mock providers",
        "reference_only",
        "Must not be deployed as live Microsoft 365 integration in Azure demo",
        "M25",
    )

    unchanged = [g for g in gaps if g["classification"] == "deploy_unchanged"]
    adapt = [g for g in gaps if g["classification"] == "adapt_required"]
    reference = [g for g in gaps if g["classification"] == "reference_only"]

    health_paths = [
        REPO_ROOT / "integration/rest/app.py",
        REPO_ROOT / "extensions/custom_app/app.py",
    ]
    health_ok = all(" /v1/health" in p.read_text(encoding="utf-8") for p in health_paths if p.is_file())

    return {
        "milestone": "M25",
        "synthetic": True,
        "inspection_method": "repository_source_review",
        "summary": {
            "deploy_unchanged_count": len(unchanged),
            "adapt_required_count": len(adapt),
            "reference_only_count": len(reference),
            "health_endpoints_present_locally": health_ok,
            "dockerfile_present": _exists("Dockerfile"),
            "graceful_shutdown_implemented_globally": False,
            "public_fixture_servers_exposed": False,
        },
        "gaps": gaps,
        "invariants_preserved": {
            "mcp_sdk_pin": "1.30.0",
            "a2a_sdk_pin": "1.3.1",
            "m4_canonical_dataset_required": True,
            "m2_copilot_gate_must_remain_failed": True,
        },
    }