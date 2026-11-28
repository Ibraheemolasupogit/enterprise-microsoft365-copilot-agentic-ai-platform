"""Dashboard authorization policy — role-aware data exposure."""

from __future__ import annotations

from typing import Any

# Deliberately restricted: employees may see summary service-health only via operations dashboard.
DASHBOARD_AUTHORIZATION_MATRIX = {
    "ROLE-EMPLOYEE": {
        "operations_dashboard": "restricted_summary",
        "security_incidents": "denied",
        "restricted_audit": "denied",
        "approval_details": "denied",
        "financial_records": "denied",
        "partner_information": "denied",
        "credentials_in_response": "denied",
    },
    "ROLE-EXEC-OPS": {
        "operations_dashboard": "executive_overview",
        "security_incidents": "summary_only",
        "restricted_audit": "denied",
        "approval_details": "denied",
        "financial_records": "summary_only",
        "partner_information": "summary_only",
        "credentials_in_response": "denied",
    },
    "ROLE-HELPDESK": {
        "operations_dashboard": "full_operations",
        "security_incidents": "operational_summary",
        "restricted_audit": "denied",
        "approval_details": "operational_metadata_only",
        "financial_records": "denied",
        "partner_information": "denied",
        "credentials_in_response": "denied",
    },
    "ROLE-IT-OPERATIONS": {
        "operations_dashboard": "full_operations",
        "security_incidents": "operational_summary",
        "restricted_audit": "metadata_only",
        "approval_details": "operational_metadata_only",
        "financial_records": "denied",
        "partner_information": "metadata_only",
        "credentials_in_response": "denied",
    },
    "ROLE-AI-ENGINEERING": {
        "operations_dashboard": "agent_and_reliability",
        "security_incidents": "denied",
        "restricted_audit": "denied",
        "approval_details": "denied",
        "financial_records": "denied",
        "partner_information": "denied",
        "credentials_in_response": "denied",
    },
    "ROLE-FINANCE-ANALYST": {
        "operations_dashboard": "denied",
        "security_incidents": "denied",
        "restricted_audit": "denied",
        "approval_details": "denied",
        "financial_records": "denied",
        "partner_information": "denied",
        "credentials_in_response": "denied",
    },
    "unauthenticated": {
        "operations_dashboard": "denied",
        "security_incidents": "denied",
        "restricted_audit": "denied",
        "approval_details": "denied",
        "financial_records": "denied",
        "partner_information": "denied",
        "credentials_in_response": "denied",
    },
}


def apply_role_redaction(payload: dict[str, Any], *, role_id: str) -> dict[str, Any]:
    policy = DASHBOARD_AUTHORIZATION_MATRIX.get(role_id, DASHBOARD_AUTHORIZATION_MATRIX["ROLE-EMPLOYEE"])
    redacted = dict(payload)
    if policy.get("operations_dashboard") == "denied":
        return {"access": "denied", "role_id": role_id, "authorization_policy": policy}
    if role_id == "ROLE-EMPLOYEE":
        redacted.pop("security_governance", None)
        redacted.pop("agent_operations", None)
        redacted["reliability_operations"] = {
            "open_alerts": (payload.get("executive_overview") or {}).get("open_alerts"),
            "label": "restricted_service_health_summary",
            "missing_data_policy": payload.get("missing_data_policy"),
            "data_provenance": payload.get("data_provenance"),
        }
        redacted["restricted_views"] = {
            "security_incidents": "not_exposed",
            "approval_details": "not_exposed",
            "partner_information": "not_exposed",
            "financial_records": "not_exposed",
            "credentials": "never_rendered",
        }
    if policy.get("restricted_audit") == "denied":
        sec = redacted.get("security_governance")
        if isinstance(sec, dict):
            sec.pop("m21_gate_snapshot", None)
    redacted["authorization_policy"] = policy
    return redacted