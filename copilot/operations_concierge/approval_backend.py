"""Approval persistence backends — in-memory (M12 default) or durable (M13)."""

from __future__ import annotations

from typing import Protocol

from copilot.operations_concierge.contracts import ApprovalRecord
from copilot.operations_concierge.state import RUNTIME_STATE


class ApprovalBackend(Protocol):
    def claim_nonce(self, nonce: str) -> bool:
        ...

    def put_approval(self, record: ApprovalRecord) -> None:
        ...

    def get_approval(self, approval_id: str) -> ApprovalRecord | None:
        ...

    def update_approval_status(
        self,
        approval_id: str,
        *,
        status: str,
        expected_row_version: int | None = None,
    ) -> tuple[bool, list[str], int | None]:
        ...


class InMemoryApprovalBackend:
    """Default M12 runtime — not durable across process restarts."""

    def claim_nonce(self, nonce: str) -> bool:
        if nonce in RUNTIME_STATE.approval_nonces:
            return False
        RUNTIME_STATE.approval_nonces.add(nonce)
        return True

    def put_approval(self, record: ApprovalRecord) -> None:
        RUNTIME_STATE.approvals[record.approval_id] = record

    def get_approval(self, approval_id: str) -> ApprovalRecord | None:
        return RUNTIME_STATE.approvals.get(approval_id)

    def update_approval_status(
        self,
        approval_id: str,
        *,
        status: str,
        expected_row_version: int | None = None,
    ) -> tuple[bool, list[str], int | None]:
        record = RUNTIME_STATE.approvals.get(approval_id)
        if not record:
            return False, ["APPROVAL_NOT_FOUND"], None
        record.status = status  # type: ignore[assignment]
        return True, [], 1