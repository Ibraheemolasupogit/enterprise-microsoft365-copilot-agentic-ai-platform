"""Durable operation ledger for mutation outcome reconciliation — not an approval engine."""

from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from integration.paths import RUNTIME_DIR

OperationState = Literal["in_progress", "committed", "failed"]


def _default_db_path() -> Path:
    override = os.environ.get("NOVA_DURABLE_OPS_DB", "").strip()
    if override:
        return Path(override)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    return RUNTIME_DIR / "durable_operations.db"


@dataclass
class DurableOperationRecord:
    operation_id: str
    state: OperationState
    mcp_tool_name: str
    idempotency_key: str | None
    approval_id: str | None
    requester_employee_id: str
    business_record_count: int
    integration_event_count: int
    approval_consumed: int
    reason_codes: list[str]


class DurableOperationLedger:
    def __init__(self, db_path: Path | None = None) -> None:
        self._path = db_path or _default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS durable_operation (
                    operation_id TEXT PRIMARY KEY,
                    state TEXT NOT NULL,
                    mcp_tool_name TEXT NOT NULL,
                    idempotency_key TEXT,
                    approval_id TEXT,
                    requester_employee_id TEXT NOT NULL,
                    business_record_count INTEGER NOT NULL DEFAULT 0,
                    integration_event_count INTEGER NOT NULL DEFAULT 0,
                    approval_consumed INTEGER NOT NULL DEFAULT 0,
                    reason_codes_json TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_durable_idempotency ON durable_operation(idempotency_key);
                """
            )

    def begin(
        self,
        *,
        operation_id: str,
        mcp_tool_name: str,
        requester_employee_id: str,
        idempotency_key: str | None = None,
        approval_id: str | None = None,
    ) -> None:
        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO durable_operation(
                    operation_id, state, mcp_tool_name, idempotency_key, approval_id,
                    requester_employee_id, created_at, updated_at
                ) VALUES (?, 'in_progress', ?, ?, ?, ?, ?, ?)
                """,
                (operation_id, mcp_tool_name, idempotency_key, approval_id, requester_employee_id, now, now),
            )

    def mark_committed(
        self,
        operation_id: str,
        *,
        business_record_count: int = 1,
        integration_event_count: int = 0,
        approval_consumed: int = 1,
    ) -> None:
        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE durable_operation
                SET state = 'committed', business_record_count = ?, integration_event_count = ?,
                    approval_consumed = ?, updated_at = ?
                WHERE operation_id = ?
                """,
                (business_record_count, integration_event_count, approval_consumed, now, operation_id),
            )

    def mark_failed(self, operation_id: str, *, reason_codes: list[str]) -> None:
        import json

        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE durable_operation
                SET state = 'failed', reason_codes_json = ?,
                    business_record_count = 0, integration_event_count = 0, approval_consumed = 0,
                    updated_at = ?
                WHERE operation_id = ?
                """,
                (json.dumps(reason_codes), now, operation_id),
            )

    def get(self, operation_id: str) -> DurableOperationRecord | None:
        import json

        with self._connect() as conn:
            row = conn.execute("SELECT * FROM durable_operation WHERE operation_id = ?", (operation_id,)).fetchone()
        if not row:
            return None
        return DurableOperationRecord(
            operation_id=row["operation_id"],
            state=row["state"],
            mcp_tool_name=row["mcp_tool_name"],
            idempotency_key=row["idempotency_key"],
            approval_id=row["approval_id"],
            requester_employee_id=row["requester_employee_id"],
            business_record_count=int(row["business_record_count"]),
            integration_event_count=int(row["integration_event_count"]),
            approval_consumed=int(row["approval_consumed"]),
            reason_codes=json.loads(row["reason_codes_json"] or "[]"),
        )

    def count_by_state(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT state, COUNT(*) AS c FROM durable_operation GROUP BY state"
            ).fetchall()
        return {row["state"]: int(row["c"]) for row in rows}