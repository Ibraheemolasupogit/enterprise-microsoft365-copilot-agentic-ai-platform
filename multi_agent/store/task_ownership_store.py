"""Persistent A2A task ownership — survives specialist process restart."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from multi_agent.paths import RUNTIME_DIR


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TaskOwnershipStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (RUNTIME_DIR / "task_ownership.db")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS a2a_task_ownership(
                    a2a_task_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    initiating_employee_id TEXT NOT NULL,
                    orchestration_id TEXT NOT NULL,
                    correlation_id TEXT NOT NULL,
                    skill_id TEXT NOT NULL,
                    business_committed INTEGER NOT NULL DEFAULT 0,
                    business_record_ref TEXT,
                    cancellation_acknowledged INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def register(
        self,
        *,
        a2a_task_id: str,
        agent_id: str,
        initiating_employee_id: str,
        orchestration_id: str,
        correlation_id: str,
        skill_id: str,
    ) -> None:
        now = _utc_now()
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO a2a_task_ownership(
                    a2a_task_id, agent_id, initiating_employee_id, orchestration_id,
                    correlation_id, skill_id, business_committed, business_record_ref,
                    cancellation_acknowledged, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 0, NULL, 0, ?, ?)
                """,
                (
                    a2a_task_id,
                    agent_id,
                    initiating_employee_id,
                    orchestration_id,
                    correlation_id,
                    skill_id,
                    now,
                    now,
                ),
            )
            conn.commit()

    def get(self, a2a_task_id: str) -> dict[str, Any] | None:
        with sqlite3.connect(self.path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM a2a_task_ownership WHERE a2a_task_id = ?", (a2a_task_id,)
            ).fetchone()
            if row is None:
                return None
            return {
                "a2a_task_id": row["a2a_task_id"],
                "agent_id": row["agent_id"],
                "initiating_employee_id": row["initiating_employee_id"],
                "orchestration_id": row["orchestration_id"],
                "correlation_id": row["correlation_id"],
                "skill_id": row["skill_id"],
                "business_committed": bool(row["business_committed"]),
                "business_record_ref": row["business_record_ref"],
                "cancellation_acknowledged": bool(row["cancellation_acknowledged"]),
            }

    def mark_business_committed(self, a2a_task_id: str, business_record_ref: str) -> None:
        now = _utc_now()
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                UPDATE a2a_task_ownership
                SET business_committed = 1, business_record_ref = ?, updated_at = ?
                WHERE a2a_task_id = ?
                """,
                (business_record_ref, now, a2a_task_id),
            )
            conn.commit()

    def mark_cancellation_acknowledged(self, a2a_task_id: str) -> None:
        now = _utc_now()
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                UPDATE a2a_task_ownership
                SET cancellation_acknowledged = 1, updated_at = ?
                WHERE a2a_task_id = ?
                """,
                (now, a2a_task_id),
            )
            conn.commit()