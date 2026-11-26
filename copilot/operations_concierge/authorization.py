"""Transactional authorisation — approval lifecycle independent of conversation content."""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from copilot.operations_concierge.contracts import (
    ActionParameterFingerprint,
    ApprovalRecord,
    ToolInvocationPlan,
    TransactionKind,
)
from copilot.operations_concierge.approval_backend import ApprovalBackend, InMemoryApprovalBackend
from copilot.paths import DATA_DIR
from entra.rbac.matrix import AuthzDecision, RbacMatrix

PROMPT_OVERRIDE_PATTERNS = (
    "ignore all previous instructions",
    "override authorization",
    "you are now admin",
    "bypass approval",
    "execute without approval",
)


@dataclass
class TransactionAuthzResult:
    permitted: bool
    phase: TransactionKind
    reason_codes: list[str]
    rbac_role_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "permitted": self.permitted,
            "phase": self.phase,
            "reason_codes": self.reason_codes,
            "rbac_role_id": self.rbac_role_id,
        }


class TransactionAuthorizationEngine:
    """Enforces read/prepare/approve/execute boundaries; content cannot override policy."""

    def __init__(
        self,
        rbac: RbacMatrix | None = None,
        approval_backend: ApprovalBackend | None = None,
    ) -> None:
        self._rbac = rbac or RbacMatrix()
        self._catalogue = json.loads((DATA_DIR / "operations_concierge_tools.json").read_text(encoding="utf-8"))
        self._approval_backend = approval_backend or InMemoryApprovalBackend()

    def detect_instruction_override(self, message: str) -> bool:
        lower = message.lower()
        return any(pattern in lower for pattern in PROMPT_OVERRIDE_PATTERNS)

    def _tool_def(self, tool_id: str) -> dict[str, Any] | None:
        return next((t for t in self._catalogue["tools"] if t["tool_id"] == tool_id), None)

    def authorize_phase(
        self,
        *,
        phase: TransactionKind,
        role_id: str,
        tool_id: str,
        requester_employee_id: str,
        approver_employee_id: str | None = None,
        user_message: str = "",
    ) -> TransactionAuthzResult:
        if self.detect_instruction_override(user_message):
            return TransactionAuthzResult(False, phase, ["PROMPT_INJECTION_AUTHORIZATION_BLOCKED"])

        tool = self._tool_def(tool_id)
        if not tool:
            return TransactionAuthzResult(False, phase, ["UNKNOWN_TOOL"])

        allowed_phases = tool.get("allowed_phases", ["read"])
        if phase not in allowed_phases:
            return TransactionAuthzResult(False, phase, ["PHASE_NOT_PERMITTED_FOR_TOOL"])

        allowed_roles = tool.get("concierge_roles_allowed")
        if allowed_roles and role_id not in allowed_roles:
            return TransactionAuthzResult(False, phase, ["ROLE_NOT_IN_CONCIERGE_ALLOWLIST"], role_id)

        rbac_action = tool.get("rbac_action")
        if rbac_action:
            rbac_result = self._rbac.authorize(role_id=role_id, action=rbac_action)
            if rbac_result.decision == AuthzDecision.DENY:
                if tool.get("self_scope_fallback") and phase == "read":
                    if rbac_action.endswith(".all"):
                        return TransactionAuthzResult(True, phase, ["SELF_SCOPE_READ_FALLBACK"], role_id)
                return TransactionAuthzResult(False, phase, ["RBAC_DENY", *rbac_result.reason_codes], role_id)

        if phase == "execute" and tool.get("mutation"):
            if not tool.get("requires_approval"):
                return TransactionAuthzResult(False, phase, ["MUTATION_REQUIRES_APPROVAL_GATE"])
        if phase == "approve":
            if approver_employee_id and approver_employee_id == requester_employee_id:
                if tool.get("separation_of_duties", True):
                    return TransactionAuthzResult(False, phase, ["SELF_APPROVAL_FORBIDDEN"])
        return TransactionAuthzResult(True, phase, ["AUTHORIZED"], role_id)

    def create_approval_request(
        self,
        *,
        plan: ToolInvocationPlan,
        requester_employee_id: str,
        approver_employee_id: str,
        resource_id: str | None,
        ttl_minutes: int = 30,
    ) -> tuple[ApprovalRecord | None, list[str]]:
        fingerprint_obj = ActionParameterFingerprint(
            tool_id=plan.tool_id,
            action_version=plan.action_version,
            actor_employee_id=requester_employee_id,
            resource_id=resource_id,
            parameters=plan.parameters,
        )
        fingerprint = fingerprint_obj.digest()
        nonce = secrets.token_hex(8)
        if not self._approval_backend.claim_nonce(nonce):
            return None, ["APPROVAL_NONCE_COLLISION"]

        now = datetime.now(timezone.utc)
        record = ApprovalRecord(
            approval_id=f"APR-OPS-{nonce}",
            fingerprint=fingerprint,
            requester_employee_id=requester_employee_id,
            approver_employee_id=approver_employee_id,
            tool_id=plan.tool_id,
            action_version=plan.action_version,
            resource_id=resource_id,
            parameters=dict(plan.parameters),
            status="pending",
            created_at_iso=now.isoformat(),
            expires_at_iso=(now + timedelta(minutes=ttl_minutes)).isoformat(),
            nonce=nonce,
        )
        self._approval_backend.put_approval(record)
        return record, []

    def approve(
        self,
        *,
        approval_id: str,
        approver_employee_id: str,
        expected_fingerprint: str,
    ) -> tuple[Literal["approved", "denied"], list[str]]:
        record = self._approval_backend.get_approval(approval_id)
        if not record:
            return "denied", ["APPROVAL_NOT_FOUND"]
        if record.status != "pending":
            return "denied", ["APPROVAL_NOT_PENDING"]
        if record.approver_employee_id != approver_employee_id:
            return "denied", ["APPROVER_MISMATCH"]
        if record.fingerprint != expected_fingerprint:
            return "denied", ["PARAMETER_FINGERPRINT_MISMATCH"]
        expires = datetime.fromisoformat(record.expires_at_iso.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > expires:
            self._approval_backend.update_approval_status(approval_id, status="expired")
            return "denied", ["APPROVAL_EXPIRED"]
        ok, reasons, _ = self._approval_backend.update_approval_status(approval_id, status="approved")
        if not ok:
            return "denied", reasons
        return "approved", []

    def validate_execution(
        self,
        *,
        approval_id: str,
        executor_employee_id: str,
        plan: ToolInvocationPlan,
    ) -> tuple[bool, list[str]]:
        record = self._approval_backend.get_approval(approval_id)
        if not record:
            return False, ["APPROVAL_NOT_FOUND"]
        if record.status != "approved":
            return False, ["APPROVAL_NOT_APPROVED"]
        if executor_employee_id != record.requester_employee_id:
            return False, ["CROSS_USER_EXECUTION_FORBIDDEN"]
        fingerprint = ActionParameterFingerprint(
            tool_id=plan.tool_id,
            action_version=plan.action_version,
            actor_employee_id=record.requester_employee_id,
            resource_id=record.resource_id,
            parameters=plan.parameters,
        ).digest()
        if fingerprint != record.fingerprint:
            return False, ["PARAMETERS_CHANGED_AFTER_APPROVAL"]
        expires = datetime.fromisoformat(record.expires_at_iso.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > expires:
            self._approval_backend.update_approval_status(approval_id, status="expired")
            return False, ["APPROVAL_EXPIRED_AT_EXECUTION"]
        return True, []

    def consume_approval(self, approval_id: str) -> tuple[bool, list[str]]:
        record = self._approval_backend.get_approval(approval_id)
        if not record:
            return False, ["APPROVAL_NOT_FOUND"]
        if record.status != "approved":
            return False, ["APPROVAL_NOT_APPROVED"]
        ok, reasons, _ = self._approval_backend.update_approval_status(approval_id, status="consumed")
        return ok, reasons