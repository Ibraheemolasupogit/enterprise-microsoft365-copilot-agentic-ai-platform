"""Human approval workspace — preserves separation of duties across runtime modes."""

from __future__ import annotations

from typing import Any

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.state import RUNTIME_STATE
from extensions.custom_app.auth import AppIdentity
from extensions.custom_app.cloud_auth import RuntimeAuthenticator


class ApprovalWorkspace:
    def __init__(self, authenticator: RuntimeAuthenticator) -> None:
        self._authz = TransactionAuthorizationEngine()
        self._authenticator = authenticator

    def list_pending(self, identity: AppIdentity) -> dict[str, Any]:
        pending = [
            {
                "approval_id": rec.approval_id,
                "status": rec.status,
                "requester_employee_id": rec.requester_employee_id,
                "approver_employee_id": rec.approver_employee_id,
                "tool_id": rec.tool_id,
                "fingerprint": rec.fingerprint,
            }
            for rec in RUNTIME_STATE.approvals.values()
            if rec.status == "pending"
        ]
        return {
            "ok": True,
            "synthetic": True,
            "requester_employee_id": identity.employee_id,
            "pending": pending,
        }

    def decide(
        self,
        *,
        approval_id: str,
        decision: str,
        identity: AppIdentity,
        fingerprint: str | None = None,
    ) -> dict[str, Any]:
        if not self._authenticator.may_approve(identity):
            return {
                "ok": False,
                "reason_codes": ["APPROVER_ROLE_REQUIRED"],
                "separation_of_duties": True,
                "synthetic": True,
            }
        fp = fingerprint or ""
        approved = decision.lower() == "approve"
        if not approved:
            ok, reasons, _ = self._authz._approval_backend.update_approval_status(approval_id, status="rejected")
            if not ok:
                return {"ok": False, "reason_codes": reasons, "synthetic": True}
            return {"ok": True, "status": "rejected", "synthetic": True}
        status, errors = self._authz.approve(
            approval_id=approval_id,
            expected_fingerprint=fp,
            approver_employee_id=identity.employee_id or "",
        )
        if errors:
            return {"ok": False, "reason_codes": errors, "synthetic": True}
        return {"ok": True, "status": status, "synthetic": True}