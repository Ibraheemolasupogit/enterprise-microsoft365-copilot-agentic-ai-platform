"""Human approver decisions — REST boundary only (not an unrestricted MCP agent tool)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from integration.authorization.transport import TransportIdentity


@dataclass
class HumanApprovalDecision:
    status: str
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "reason_codes": self.reason_codes}


class HumanApprovalService:
    """Records human approver decisions through the existing M12/M13 authorization engine."""

    def __init__(self, authz: TransactionAuthorizationEngine) -> None:
        self._authz = authz

    def approve(
        self,
        *,
        approval_id: str,
        expected_fingerprint: str,
        identity: TransportIdentity,
    ) -> HumanApprovalDecision:
        if identity.employee_id != "STAFF-SYN-00005":
            return HumanApprovalDecision("denied", ["APPROVER_IDENTITY_MISMATCH"])
        if identity.concierge_role_id not in {"ROLE-HELPDESK", "ROLE-SERVICE-DESK-LEAD"}:
            return HumanApprovalDecision("denied", ["APPROVER_ROLE_DENIED"])
        outcome, reasons = self._authz.approve(
            approval_id=approval_id,
            approver_employee_id=identity.employee_id or "",
            expected_fingerprint=expected_fingerprint,
        )
        if outcome == "approved":
            return HumanApprovalDecision("approved", reasons)
        return HumanApprovalDecision("denied", reasons)