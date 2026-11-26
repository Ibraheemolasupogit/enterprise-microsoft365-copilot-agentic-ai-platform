"""Durable orchestration and task persistence."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from multi_agent.store.schema import DDL_STATEMENTS, SCHEMA_VERSION


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OrchestrationDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ensure_schema(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            for ddl in DDL_STATEMENTS:
                conn.execute(ddl)
            if conn.execute("SELECT 1 FROM schema_meta WHERE key='version'").fetchone() is None:
                conn.execute(
                    "INSERT INTO schema_meta(key, value) VALUES ('version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            conn.commit()

    def reset(self) -> None:
        if self.path.exists():
            self.path.unlink()
        self._ensure_schema()

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_orchestration(
        self,
        *,
        orchestration_id: str,
        correlation_id: str,
        initiating_employee_id: str,
        coordinating_agent_id: str,
        plan: dict[str, Any],
        status: str = "running",
    ) -> None:
        now = _utc_now()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO orchestrations(
                    orchestration_id, correlation_id, initiating_employee_id,
                    coordinating_agent_id, plan_json, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    orchestration_id,
                    correlation_id,
                    initiating_employee_id,
                    coordinating_agent_id,
                    json.dumps(plan, sort_keys=True),
                    status,
                    now,
                    now,
                ),
            )

    def record_task(
        self,
        *,
        task_id: str,
        orchestration_id: str,
        delegated_agent_id: str,
        skill_id: str,
        correlation_id: str,
        initiating_employee_id: str,
        status: str,
        input_envelope: dict[str, Any],
        delegation_depth: int,
        parent_task_id: str | None = None,
        a2a_remote_task_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        """Returns False when idempotency_key duplicates an existing task."""
        now = _utc_now()
        with self.transaction() as conn:
            if idempotency_key:
                existing = conn.execute(
                    """
                    SELECT task_id FROM orchestration_tasks
                    WHERE orchestration_id = ? AND idempotency_key = ?
                    """,
                    (orchestration_id, idempotency_key),
                ).fetchone()
                if existing:
                    return False
            conn.execute(
                """
                INSERT INTO orchestration_tasks(
                    task_id, orchestration_id, parent_task_id, a2a_remote_task_id,
                    delegated_agent_id, skill_id, correlation_id, initiating_employee_id,
                    status, input_envelope_json, attempt_history_json, artifact_refs_json,
                    delegation_depth, idempotency_key, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    orchestration_id,
                    parent_task_id,
                    a2a_remote_task_id,
                    delegated_agent_id,
                    skill_id,
                    correlation_id,
                    initiating_employee_id,
                    status,
                    json.dumps(input_envelope, sort_keys=True),
                    json.dumps([], sort_keys=True),
                    json.dumps([], sort_keys=True),
                    delegation_depth,
                    idempotency_key,
                    now,
                    now,
                ),
            )
            return True

    def update_task(
        self,
        task_id: str,
        *,
        status: str | None = None,
        output_envelope: dict[str, Any] | None = None,
        a2a_remote_task_id: str | None = None,
        failure_classification: str | None = None,
        cancellation_state: str | None = None,
        attempt_event: dict[str, Any] | None = None,
        artifact_ref: dict[str, Any] | None = None,
    ) -> None:
        now = _utc_now()
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM orchestration_tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise KeyError(task_id)
            attempts = json.loads(row["attempt_history_json"])
            artifacts = json.loads(row["artifact_refs_json"])
            if attempt_event:
                attempts.append(attempt_event)
            if artifact_ref:
                artifacts.append(artifact_ref)
            conn.execute(
                """
                UPDATE orchestration_tasks SET
                    status = COALESCE(?, status),
                    output_envelope_json = COALESCE(?, output_envelope_json),
                    a2a_remote_task_id = COALESCE(?, a2a_remote_task_id),
                    failure_classification = COALESCE(?, failure_classification),
                    cancellation_state = COALESCE(?, cancellation_state),
                    attempt_history_json = ?,
                    artifact_refs_json = ?,
                    updated_at = ?
                WHERE task_id = ?
                """,
                (
                    status,
                    json.dumps(output_envelope, sort_keys=True) if output_envelope else None,
                    a2a_remote_task_id,
                    failure_classification,
                    cancellation_state,
                    json.dumps(attempts, sort_keys=True),
                    json.dumps(artifacts, sort_keys=True),
                    now,
                    task_id,
                ),
            )

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orchestration_tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                return None
            return self._row_to_task(row)

    def get_orchestration(self, orchestration_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orchestrations WHERE orchestration_id = ?",
                (orchestration_id,),
            ).fetchone()
            if row is None:
                return None
            return {
                "orchestration_id": row["orchestration_id"],
                "correlation_id": row["correlation_id"],
                "initiating_employee_id": row["initiating_employee_id"],
                "coordinating_agent_id": row["coordinating_agent_id"],
                "plan": json.loads(row["plan_json"]),
                "status": row["status"],
                "version": row["version"],
            }

    def list_tasks_for_orchestration(self, orchestration_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM orchestration_tasks WHERE orchestration_id = ? ORDER BY created_at",
                (orchestration_id,),
            ).fetchall()
            return [self._row_to_task(r) for r in rows]

    def append_audit(
        self, orchestration_id: str, event_type: str, payload: dict[str, Any], task_id: str | None = None
    ) -> None:
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO orchestration_audit(orchestration_id, task_id, event_type, payload_json, recorded_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (orchestration_id, task_id, event_type, json.dumps(payload, sort_keys=True), _utc_now()),
            )

    def complete_orchestration(self, orchestration_id: str, status: str) -> None:
        with self.transaction() as conn:
            conn.execute(
                "UPDATE orchestrations SET status = ?, updated_at = ? WHERE orchestration_id = ?",
                (status, _utc_now(), orchestration_id),
            )

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "task_id": row["task_id"],
            "orchestration_id": row["orchestration_id"],
            "parent_task_id": row["parent_task_id"],
            "a2a_remote_task_id": row["a2a_remote_task_id"],
            "delegated_agent_id": row["delegated_agent_id"],
            "skill_id": row["skill_id"],
            "correlation_id": row["correlation_id"],
            "initiating_employee_id": row["initiating_employee_id"],
            "status": row["status"],
            "input_envelope": json.loads(row["input_envelope_json"]),
            "output_envelope": json.loads(row["output_envelope_json"]) if row["output_envelope_json"] else None,
            "attempt_history": json.loads(row["attempt_history_json"]),
            "artifact_refs": json.loads(row["artifact_refs_json"]),
            "cancellation_state": row["cancellation_state"],
            "failure_classification": row["failure_classification"],
            "delegation_depth": row["delegation_depth"],
            "idempotency_key": row["idempotency_key"],
        }

    @staticmethod
    def new_task_id() -> str:
        return f"ORCH-TASK-{uuid.uuid4().hex[:12].upper()}"