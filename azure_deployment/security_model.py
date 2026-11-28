"""Cloud deployment security model and threat summary (design-only for M25)."""

from __future__ import annotations

from typing import Any


def build_security_model() -> dict[str, Any]:
    local_simulations = [
        "fixture Bearer authentication (M16/M18)",
        "simulated Entra Conditional Access (M6)",
        "local human approval service without native Power Automate",
        "loopback-only A2A without mTLS",
        "SQLite RBAC without native Purview labels",
    ]

    azure_controls_m26_plus = [
        "least_privilege Azure RBAC on dedicated resource group",
        "GitHub Actions OIDC federated credential for deployment identity",
        "user-assigned managed identity for runtime secret access",
        "Azure Key Vault for signing keys and synthetic fixture rotation",
        "HTTPS ingress on Container Apps with minimum TLS 1.2",
        "Entra application authentication replacing fixture tokens for external users",
        "request validation and rate limiting at ingress or application layer",
        "Container image vulnerability scanning in ACR",
        "log redaction for correlation identifiers and synthetic employee IDs",
    ]

    threats = [
        {
            "id": "T-CD-01",
            "threat": "Public exposure of fixture-authenticated REST API",
            "impact": "high",
            "mitigation": "Block M27 ingress until Entra JWT validation; keep fixture auth disabled externally",
        },
        {
            "id": "T-CD-02",
            "threat": "SQLite data corruption under multiple replicas",
            "impact": "medium",
            "mitigation": "maxReplicas=1; read-only demo path; optional Azure Files exclusive lease",
        },
        {
            "id": "T-CD-03",
            "threat": "Over-privileged deployment service principal",
            "impact": "high",
            "mitigation": "Scoped RG contributor; separate runtime MI; no subscription-wide delete rights",
        },
        {
            "id": "T-CD-04",
            "threat": "Secret leakage via logs or CI artefacts",
            "impact": "high",
            "mitigation": "Key Vault references; Gitleaks in CI; redaction filters",
        },
        {
            "id": "T-CD-05",
            "threat": "Residual billable resources after teardown",
            "impact": "medium",
            "mitigation": "M28 verification script; soft-deleted Key Vault purge checklist",
        },
    ]

    return {
        "milestone": "M25",
        "synthetic": True,
        "design_only_m25": True,
        "live_authentication_implemented": False,
        "live_identities_provisioned": False,
        "controls": {
            "least_privilege_rbac": "planned_m26",
            "github_oidc_federation": "planned_m26",
            "separate_deployment_runtime_identities": "planned_m26",
            "managed_identity_resource_access": "planned_m26",
            "key_vault_secret_management": "planned_m26",
            "https_ingress": "planned_m27",
            "entra_application_authentication": "planned_m26",
            "internal_service_communication": "in_container_localhost",
            "human_approval_enforcement": "preserved_from_m19",
            "delegation_assertion_integrity": "key_vault_backed_planned",
            "container_hardening": "planned_m26",
            "dependency_vulnerability_management": "pip_audit_in_ci",
            "synthetic_data_isolation": "no_real_patient_data",
        },
        "local_simulations_not_native_azure": local_simulations,
        "azure_controls_required_before_m27": azure_controls_m26_plus,
        "threats": threats,
    }