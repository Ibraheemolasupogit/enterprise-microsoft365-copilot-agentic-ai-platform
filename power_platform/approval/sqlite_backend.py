"""SQLite-backed approval persistence for M13."""

from __future__ import annotations

from copilot.operations_concierge.contracts import ApprovalRecord
from power_platform.store.database import WorkflowDatabase


class SqliteApprovalBackend:
    def __init__(self, database: WorkflowDatabase) -> None:
        self._db = database

    def claim_nonce(self, nonce: str) -> bool:
        return self._db.claim_nonce(nonce)

    def put_approval(self, record: ApprovalRecord) -> None:
        self._db.put_approval(record)

    def get_approval(self, approval_id: str) -> ApprovalRecord | None:
        return self._db.get_approval(approval_id)

    def update_approval_status(
        self,
        approval_id: str,
        *,
        status: str,
        expected_row_version: int | None = None,
    ) -> tuple[bool, list[str], int | None]:
        if expected_row_version is None:
            expected_row_version = self._db.approval_row_version(approval_id)
        return self._db.update_approval_status(
            approval_id,
            status=status,
            expected_row_version=expected_row_version,
        )