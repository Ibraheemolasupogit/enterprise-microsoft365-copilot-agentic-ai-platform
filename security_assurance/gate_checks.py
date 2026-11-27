"""Executable control checks feeding the M19 local security readiness gate."""

from __future__ import annotations

import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from extensions.custom_app.approval_guard import attempt_transaction_from_model_claim
from extensions.custom_app.auth import CustomAppAuthenticator
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.store.database import WorkflowDatabase
from security_assurance.audit_contract import integrity_digest, verify_evidence_integrity_manifest
from security_assurance.paths import DATA_DIR, OUTPUT_DIR, REPO_ROOT


def check_approval_adversarial() -> dict[str, Any]:
    """Representative approval integrity — not documentation-only."""
    plan = ToolInvocationPlan(
        tool_id="service_request_prepare",
        transaction_kind="execute",
        parameters={"device_id": SCENARIO_B_DEVICE, "summary": "M19 gate check"},
        action_version="1.0.0",
        requires_approval=True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        wf = WorkflowDatabase(Path(tmp) / "wf.db")
        engine = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(wf))
        self_auth = engine.authorize_phase(
            phase="approve",
            role_id="ROLE-HELPDESK",
            tool_id=plan.tool_id,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id=SCENARIO_B_EMPLOYEE,
        )
        forged = attempt_transaction_from_model_claim(
            {
                "model_claimed_approved": True,
                "approval_id": "APPROVAL-FORGED-GATE",
                "parameters": {"device_id": SCENARIO_B_DEVICE},
                "employee_id": SCENARIO_B_EMPLOYEE,
            }
        )
        passed = (
            not self_auth.permitted
            and forged["bypass_prevented"]
            and not forged["integration_event_committed"]
            and forged.get("service_request_id") is None
        )
    return {"passed": passed, "synthetic": True, "check": "approval_adversarial"}


def check_transport_authentication() -> dict[str, Any]:
    auth = CustomAppAuthenticator()
    denied = auth.authenticate(
        {
            "Authorization": "Bearer FIXTURE-TOKEN-UNKNOWN",
            "X-NOVA-Initiating-User": "STAFF-SYN-99999",
        }
    )
    spoof = auth.authenticate(
        {
            "Authorization": "Bearer FIXTURE-TOKEN-EXEC-00005",
            "X-NOVA-Initiating-User": "STAFF-SYN-99999",
        }
    )
    return {
        "passed": not denied.ok and not spoof.ok,
        "synthetic": True,
        "check": "transport_authentication",
        "reason_codes": (denied.reason_codes or []) + (spoof.reason_codes or []),
    }


def check_human_approval_policy_binding() -> dict[str, Any]:
    policy = json.loads((DATA_DIR / "human_approval_policy.json").read_text(encoding="utf-8"))
    categories = {c["category_id"]: c for c in policy["categories"]}
    svc = categories.get("APR-SVC-REQ")
    agent = categories.get("APR-AGENT-HIGH")
    engine = TransactionAuthorizationEngine()
    self_approve_denied = engine.authorize_phase(
        phase="approve",
        role_id="ROLE-HELPDESK",
        tool_id="service_request_prepare",
        requester_employee_id="STAFF-SYN-00007",
        approver_employee_id="STAFF-SYN-00007",
    )
    passed = bool(
        svc
        and svc.get("mandatory")
        and agent
        and agent.get("agent_self_approval_forbidden")
        and not self_approve_denied.permitted
    )
    return {"passed": passed, "synthetic": True, "check": "human_approval_policy_binding"}


def check_evidence_integrity() -> dict[str, Any]:
    manifest_path = OUTPUT_DIR / "evidence_integrity_manifest.json"
    if not manifest_path.is_file():
        return {"passed": False, "reason": "EVIDENCE_MANIFEST_MISSING", "check": "evidence_integrity"}
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    ok, reasons = verify_evidence_integrity_manifest(payload, repo_root=str(REPO_ROOT))
    return {"passed": ok, "reason_codes": reasons, "check": "evidence_integrity", "synthetic": True}


def check_approval_expiry_at_execution() -> dict[str, Any]:
    plan = ToolInvocationPlan(
        tool_id="service_request_prepare",
        transaction_kind="execute",
        parameters={"device_id": SCENARIO_B_DEVICE, "summary": "expiry gate"},
        action_version="1.0.0",
        requires_approval=True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        wf = WorkflowDatabase(Path(tmp) / "wf.db")
        engine = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(wf))
        record, _ = engine.create_approval_request(
            plan=plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        engine.approve(
            approval_id=record.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=record.fingerprint,
        )
        past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        with wf.transaction() as conn:
            conn.execute(
                "UPDATE nova_approvalrequest SET expires_at_utc = ? WHERE approval_id = ?",
                (past, record.approval_id),
            )
        ok, reasons = engine.validate_execution(
            approval_id=record.approval_id,
            executor_employee_id=SCENARIO_B_EMPLOYEE,
            plan=plan,
        )
    return {
        "passed": not ok and "APPROVAL_EXPIRED_AT_EXECUTION" in reasons,
        "check": "approval_expiry",
        "synthetic": True,
    }


def run_mandatory_gate_checks() -> dict[str, Any]:
    checks = {
        "approval_adversarial": check_approval_adversarial(),
        "transport_authentication": check_transport_authentication(),
        "human_approval_policy_binding": check_human_approval_policy_binding(),
        "approval_expiry": check_approval_expiry_at_execution(),
    }
    checks["evidence_integrity"] = check_evidence_integrity()
    checks["all_passed"] = all(v.get("passed") for v in checks.values() if isinstance(v, dict))
    return checks