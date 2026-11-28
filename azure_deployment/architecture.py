"""Target Azure architecture summary for minimal vs reference deployment."""

from __future__ import annotations

from typing import Any


def build_target_architecture() -> dict[str, Any]:
    minimal = {
        "name": "minimal_viable_portfolio_deployment",
        "region": "uksouth",
        "components": [
            "Dedicated resource group",
            "Azure Container Registry (Basic)",
            "Container Apps environment (consumption)",
            "Single Container App (min 0, max 1 replica)",
            "Monolithic Python image: custom app + internal MCP stdio + in-process A2A",
            "Optional small Azure Files share for SQLite (single writer)",
        ],
        "ingress": "HTTPS external on Container Apps",
        "secrets": "Key Vault references (planned M26)",
        "ci_cd": "GitHub Actions build/push with OIDC (planned M26)",
        "monitoring": "Container Apps logs + optional Log Analytics workspace",
    }

    reference = {
        "name": "production_reference_architecture",
        "additional_components": [
            "User-assigned managed identities (deploy + runtime)",
            "Log Analytics + Application Insights",
            "Private endpoints (optional)",
            "Entra ID app registration with enforced CA",
            "ACR geo-replication (not required for portfolio)",
            "Bicep modules with what-if gate",
        ],
        "explicitly_deferred": [
            "Separate microservice per agent",
            "Public MCP HTTP endpoint",
            "Multi-region active-active",
        ],
    }

    comparison = [
        {"dimension": "security", "minimal": "acceptable_for_synthetic_demo", "reference": "stronger_secret_and_identity_separation"},
        {"dimension": "operational_complexity", "minimal": "low", "reference": "moderate"},
        {"dimension": "cost", "minimal": "fits_£5_one_hour_target", "reference": "may_exceed_without_tight_teardown"},
        {"dimension": "reproducibility", "minimal": "high_with_bicep_m26", "reference": "high"},
        {"dimension": "reliability", "minimal": "single_replica", "reference": "revision_rollback_tested"},
        {"dimension": "portfolio_value", "minimal": "high", "reference": "higher_assurance_story"},
        {"dimension": "teardown_complexity", "minimal": "low", "reference": "moderate"},
    ]

    return {
        "milestone": "M25",
        "synthetic": True,
        "decision": "adopt_minimal_viable_for_m27_with_reference_documentation",
        "mcp_stdio_boundary": "internal_subprocess_only",
        "minimal_viable": minimal,
        "production_reference": reference,
        "comparison_matrix": comparison,
        "adr_reference": "ADR-035",
    }