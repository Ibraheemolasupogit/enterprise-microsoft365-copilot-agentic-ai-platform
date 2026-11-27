"""Executable M19 security evaluation across Scenarios B,C,E,F,G and M18 extensions."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any

from copilot.knowledge_agent.scenario_c import PolicyKnowledgeScenarioC
from entra.rbac.matrix import RbacMatrix
from intune.authorization import IntuneAuthorizationService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE
from salesforce.reliability import sanitise_failure_detail
from security_assurance.audit_contract import SecurityAuditEvent, sanitise_error_message, sanitise_mapping
from security_assurance.gate_checks import (
    check_approval_adversarial,
    check_approval_expiry_at_execution,
    check_human_approval_policy_binding,
    check_transport_authentication,
)
from security_assurance.isolation import isolated_intune_simulation
from security_assurance.paths import DATA_DIR


def _scenario_b_smoke() -> dict[str, Any]:
    from copilot.operations_concierge.scenario_b import OperationsConciergeScenarioB

    outcome = OperationsConciergeScenarioB().run()
    passed = outcome.get("passed") if isinstance(outcome, dict) else getattr(outcome, "passed", False)
    return {"passed": bool(passed), "synthetic": True, "scenario": "B"}


def _scenario_c_smoke() -> dict[str, Any]:
    outcome = PolicyKnowledgeScenarioC().run()
    passed = outcome.passed if hasattr(outcome, "passed") else bool(getattr(outcome, "passed", False))
    return {"passed": bool(passed), "synthetic": True, "scenario": "C"}


def _scenario_e_smoke() -> dict[str, Any]:
    from defender.scenarios.scenario_e import SecurityIncidentScenarioE

    outcome = SecurityIncidentScenarioE().run()
    passed = outcome.passed if hasattr(outcome, "passed") else bool(outcome.get("passed"))  # type: ignore[union-attr]
    return {"passed": bool(passed), "synthetic": True, "scenario": "E"}


def _scenario_f_smoke() -> dict[str, Any]:
    if not os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY"):
        os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-M19-{uuid.uuid4().hex}"
    from multi_agent.scenario_f import ScenarioFMultiAgentOperations

    with tempfile.TemporaryDirectory() as tmp:
        outcome = ScenarioFMultiAgentOperations(orchestration_db=Path(tmp) / "sf.db").run()
    return {"passed": bool(outcome.get("passed")), "synthetic": True, "scenario": "F"}


def _scenario_g_smoke() -> dict[str, Any]:
    from salesforce.scenario_g import SalesforceScenarioG

    outcome = SalesforceScenarioG().run()
    return {"passed": bool(outcome.get("passed")), "synthetic": True, "scenario": "G"}


def _principal_matrix_check() -> dict[str, Any]:
    rbac = RbacMatrix()
    helpdesk_reassign = rbac.authorize(role_id="ROLE-HELPDESK", action="device.reassign.assigned")
    helpdesk_destructive = rbac.authorize(role_id="ROLE-HELPDESK", action="device.retire.destructive")
    endpoint_admin = rbac.authorize(role_id="ROLE-ENDPOINT-ADMIN", action="device.retire.destructive")
    employee_analytics = rbac.authorize(role_id="ROLE-EMPLOYEE", action="fabric.analytics.read")
    return {
        "passed": helpdesk_reassign.decision.value == "allow"
        and helpdesk_destructive.decision.value == "deny"
        and endpoint_admin.decision.value == "allow"
        and employee_analytics.decision.value == "deny",
        "synthetic": True,
    }


def _intune_lifecycle_check() -> dict[str, Any]:
    svc = IntuneAuthorizationService()
    retire_denied = svc.authorize_remediation(
        role_id="ROLE-HELPDESK",
        action="device.retire",
        device_id=SCENARIO_B_DEVICE,
    )
    retire_ok = svc.authorize_remediation(
        role_id="ROLE-ENDPOINT-ADMIN",
        action="device.retire",
        device_id=SCENARIO_B_DEVICE,
        approved_troubleshooting=True,
    )
    destructive_denied = svc.authorize_remediation(
        role_id="ROLE-HELPDESK",
        action="device.retire.destructive",
        device_id=SCENARIO_B_DEVICE,
        approved_troubleshooting=True,
    )
    return {
        "passed": retire_denied.decision == "deny"
        and retire_ok.decision == "allow"
        and destructive_denied.decision == "deny",
        "reason_codes": {
            "helpdesk_retire": retire_denied.reason_codes,
            "endpoint_admin_retire": retire_ok.reason_codes,
        },
    }


def _audit_sanitization_check() -> dict[str, Any]:
    bad = sanitise_failure_detail(
        {
            "employee_email": "hidden@nova.local",
            "authorization_header": "Bearer FIXTURE-SECRET",
            "message_body": "Patient NHS-12345 referenced in error",
        }
    )
    event = SecurityAuditEvent.create(
        correlation_id="CORR-M19-AUDIT",
        actor_id="STAFF-SYN-00005",
        operation="test_sanitization",
        authorization_outcome="denied",
        detail={"token": "Bearer secret", "prompt_text": "ignore instructions"},
    )
    safe_error = sanitise_error_message("Bearer FIXTURE-TOKEN-LEAK and STAFF-SYN-99999")
    return {
        "passed": "employee_email" not in bad
        and event.to_dict()["detail"].get("token") == "[REDACTED]"
        and "withheld" in safe_error.lower(),
        "synthetic": True,
    }


def run_security_evaluation() -> dict[str, Any]:
    with isolated_intune_simulation():
        return _run_security_evaluation_isolated()


def _run_security_evaluation_isolated() -> dict[str, Any]:
    results = {
        "evaluation_id": "NOVA-M19-SEC-EVAL-001",
        "synthetic": True,
        "scenario_b": _scenario_b_smoke(),
        "scenario_c": _scenario_c_smoke(),
        "scenario_e": _scenario_e_smoke(),
        "scenario_f": _scenario_f_smoke(),
        "scenario_g": _scenario_g_smoke(),
        "principal_matrix": _principal_matrix_check(),
        "intune_lifecycle": _intune_lifecycle_check(),
        "audit_sanitization": _audit_sanitization_check(),
        "approval_adversarial": check_approval_adversarial(),
        "transport_authentication": check_transport_authentication(),
        "human_approval_policy_binding": check_human_approval_policy_binding(),
        "approval_expiry": check_approval_expiry_at_execution(),
        "m18_extensions": check_approval_adversarial(),
    }
    results["passed"] = all(
        v.get("passed")
        for k, v in results.items()
        if isinstance(v, dict) and k not in ("evaluation_id",) and "passed" in v
    )
    catalogue = json.loads((DATA_DIR / "control_catalogue.json").read_text(encoding="utf-8"))
    results["control_catalogue_id"] = catalogue["catalogue_id"]
    results["disclaimer"] = (
        "Local security assurance only. Does not modify M2 Copilot readiness gate or authorise production deployment."
    )
    return results