"""Durable local workflow store — SQLite via stdlib."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator, Iterator

from copilot.operations_concierge.contracts import ApprovalRecord
from power_platform.store.schema import DDL_STATEMENTS, SCHEMA_VERSION


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class WorkflowDatabase:
    """Transaction boundaries with referential integrity and optimistic concurrency."""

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
            row = conn.execute("SELECT value FROM schema_meta WHERE key = 'version'").fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO schema_meta(key, value) VALUES ('version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            conn.commit()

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

    def reset(self) -> None:
        if self.path.exists():
            self.path.unlink()
        self._ensure_schema()

    # --- Approval backend (M12 contracts) ---

    def claim_nonce(self, nonce: str) -> bool:
        with self.transaction() as conn:
            try:
                conn.execute(
                    "INSERT INTO approval_nonce_registry(nonce) VALUES (?)",
                    (nonce,),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def put_approval(self, record: ApprovalRecord) -> None:
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO nova_approvalrequest(
                    approval_id, action_request_id, fingerprint,
                    requester_employee_id, approver_employee_id,
                    tool_id, action_version, resource_id, parameters_json,
                    status, nonce, created_at_utc, expires_at_utc, row_version
                ) VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    record.approval_id,
                    record.fingerprint,
                    record.requester_employee_id,
                    record.approver_employee_id,
                    record.tool_id,
                    record.action_version,
                    record.resource_id,
                    json.dumps(record.parameters, sort_keys=True),
                    record.status,
                    record.nonce,
                    record.created_at_iso,
                    record.expires_at_iso,
                ),
            )

    def get_approval(self, approval_id: str) -> ApprovalRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
        if not row:
            return None
        return ApprovalRecord(
            approval_id=row["approval_id"],
            fingerprint=row["fingerprint"],
            requester_employee_id=row["requester_employee_id"],
            approver_employee_id=row["approver_employee_id"],
            tool_id=row["tool_id"],
            action_version=row["action_version"],
            resource_id=row["resource_id"],
            parameters=json.loads(row["parameters_json"]),
            status=row["status"],
            created_at_iso=row["created_at_utc"],
            expires_at_iso=row["expires_at_utc"],
            nonce=row["nonce"],
        )

    def approval_row_version(self, approval_id: str) -> int | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT row_version FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
        return int(row["row_version"]) if row else None

    def update_approval_status(
        self,
        approval_id: str,
        *,
        status: str,
        expected_row_version: int | None = None,
    ) -> tuple[bool, list[str], int | None]:
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT row_version, status FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
            if not row:
                return False, ["APPROVAL_NOT_FOUND"], None
            current_version = int(row["row_version"])
            if expected_row_version is not None and expected_row_version != current_version:
                return False, ["OPTIMISTIC_CONCURRENCY_CONFLICT"], current_version
            updated = conn.execute(
                """
                UPDATE nova_approvalrequest
                SET status = ?, row_version = row_version + 1
                WHERE approval_id = ? AND row_version = ?
                """,
                (status, approval_id, current_version),
            )
            if updated.rowcount != 1:
                return False, ["OPTIMISTIC_CONCURRENCY_CONFLICT"], current_version
            conn.execute(
                """
                INSERT INTO nova_auditrecord(audit_id, entity_logical_name, record_id,
                    actor_employee_id, operation, detail_json, created_at_utc)
                VALUES (?, 'nova_approvalrequest', ?, 'SYSTEM', 'status_change', ?, ?)
                """,
                (
                    f"AUD-{uuid.uuid4().hex[:12]}",
                    approval_id,
                    json.dumps({"status": status, "prior_status": row["status"]}),
                    _utc_now(),
                ),
            )
            return True, [], current_version + 1

    def record_approval_decision(
        self,
        *,
        approval_id: str,
        decider_employee_id: str,
        decision: str,
        reason_codes: list[str],
    ) -> None:
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO nova_approvaldecision(
                    decision_id, approval_id, decider_employee_id,
                    decision, reason_codes_json, decided_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    f"DEC-{uuid.uuid4().hex[:12]}",
                    approval_id,
                    decider_employee_id,
                    decision,
                    json.dumps(reason_codes),
                    _utc_now(),
                ),
            )

    # --- Core entities ---

    def insert_action_request(
        self,
        *,
        tool_id: str,
        action_version: str,
        requester_employee_id: str,
        business_unit_id: str,
        owner_employee_id: str,
        parameters: dict[str, Any],
        idempotency_key: str | None,
        status: str = "received",
    ) -> str:
        action_id = f"ACT-{uuid.uuid4().hex[:12]}"
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO nova_actionrequest(
                    action_request_id, tool_id, action_version,
                    requester_employee_id, business_unit_id, owner_employee_id,
                    idempotency_key, parameters_json, status, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    tool_id,
                    action_version,
                    requester_employee_id,
                    business_unit_id,
                    owner_employee_id,
                    idempotency_key,
                    json.dumps(parameters, sort_keys=True),
                    status,
                    _utc_now(),
                ),
            )
        return action_id

    def find_workflow_by_idempotency(self, key: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT execution_id, entity_id, workflow_type, correlation_id, status
                FROM nova_workflowexecution WHERE idempotency_key = ?
                """,
                (key,),
            ).fetchone()
        return dict(row) if row else None

    def find_action_by_idempotency(self, key: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT action_request_id FROM nova_actionrequest WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return row["action_request_id"] if row else None

    def get_action_request_by_idempotency(self, key: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM nova_actionrequest WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return dict(row) if row else None

    def get_purchaserequisition(self, requisition_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM nova_purchaserequisition WHERE requisition_id = ?",
                (requisition_id,),
            ).fetchone()
        return dict(row) if row else None

    def execute_service_request_workflow(
        self,
        *,
        approval_id: str,
        title: str,
        category: str,
        device_id: str | None,
        requester_employee_id: str,
        business_unit_id: str,
        owner_employee_id: str,
        tool_id: str,
        action_version: str,
        parameters: dict[str, Any],
        idempotency_key: str | None,
        correlation_id: str,
        m14_payload: dict[str, Any],
        _test_inject_failure_after_consume: bool = False,
    ) -> tuple[str, str, list[str]]:
        """Atomic: action request, approval consumption, business record, audit, integration event."""
        reasons: list[str] = []
        with self.transaction() as conn:
            approval = conn.execute(
                "SELECT status, row_version FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
            if not approval:
                return "", "", ["APPROVAL_NOT_FOUND"]
            if approval["status"] != "approved":
                return "", "", ["APPROVAL_NOT_APPROVED"]

            if idempotency_key:
                prior = conn.execute(
                    "SELECT execution_id, entity_id FROM nova_workflowexecution WHERE idempotency_key = ?",
                    (idempotency_key,),
                ).fetchone()
                if prior:
                    return prior["entity_id"], prior["execution_id"], ["IDEMPOTENT_REPLAY"]

            consumed = conn.execute(
                """
                UPDATE nova_approvalrequest
                SET status = 'consumed', row_version = row_version + 1
                WHERE approval_id = ? AND status = 'approved' AND row_version = ?
                """,
                (approval_id, approval["row_version"]),
            )
            if consumed.rowcount != 1:
                return "", "", ["APPROVAL_CONSUME_CONFLICT"]

            if _test_inject_failure_after_consume:
                raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")

            action_request_id = f"ACT-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO nova_actionrequest(
                    action_request_id, tool_id, action_version,
                    requester_employee_id, business_unit_id, owner_employee_id,
                    idempotency_key, parameters_json, status, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?)
                """,
                (
                    action_request_id,
                    tool_id,
                    action_version,
                    requester_employee_id,
                    business_unit_id,
                    owner_employee_id,
                    idempotency_key,
                    json.dumps(parameters, sort_keys=True),
                    _utc_now(),
                ),
            )

            service_request_id = f"SR-SYN-{uuid.uuid4().hex[:10]}"
            conn.execute(
                """
                INSERT INTO nova_servicerequest(
                    service_request_id, action_request_id, approval_id,
                    title, category, device_id, requester_employee_id,
                    business_unit_id, owner_employee_id, status, correlation_id,
                    created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'submitted', ?, ?)
                """,
                (
                    service_request_id,
                    action_request_id,
                    approval_id,
                    title,
                    category,
                    device_id,
                    requester_employee_id,
                    business_unit_id,
                    owner_employee_id,
                    correlation_id,
                    _utc_now(),
                ),
            )
            execution_id = f"WFX-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO nova_workflowexecution(
                    execution_id, workflow_type, entity_id, status, approval_id,
                    idempotency_key, correlation_id, started_at_utc, completed_at_utc
                ) VALUES (?, 'service_request', ?, 'completed', ?, ?, ?, ?, ?)
                """,
                (
                    execution_id,
                    service_request_id,
                    approval_id,
                    idempotency_key,
                    correlation_id,
                    _utc_now(),
                    _utc_now(),
                ),
            )
            event_id = f"EVT-{uuid.uuid4().hex[:12]}"
            payload = {
                **m14_payload,
                "service_request_id": service_request_id,
                "correlation_id": correlation_id,
                "dynamics_case_persisted": False,
                "implementation_status": "planned_m14",
            }
            conn.execute(
                """
                INSERT INTO nova_integrationevent(
                    event_id, integration_target, event_type, correlation_id,
                    payload_json, dynamics_persisted, created_at_utc
                ) VALUES (?, 'dynamics_365_customer_service', 'service_case_create_request', ?, ?, 0, ?)
                """,
                (event_id, correlation_id, json.dumps(payload, sort_keys=True), _utc_now()),
            )
            conn.execute(
                """
                INSERT INTO nova_auditrecord(audit_id, entity_logical_name, record_id,
                    actor_employee_id, operation, detail_json, created_at_utc)
                VALUES (?, 'nova_servicerequest', ?, ?, 'create', ?, ?)
                """,
                (
                    f"AUD-{uuid.uuid4().hex[:12]}",
                    service_request_id,
                    requester_employee_id,
                    json.dumps({"correlation_id": correlation_id, "approval_id": approval_id}),
                    _utc_now(),
                ),
            )
        return service_request_id, execution_id, reasons

    def execute_procurement_workflow(
        self,
        *,
        approval_id: str,
        item_id: str,
        quantity: int,
        cost_centre_id: str,
        amount_gbp_est: float,
        requester_employee_id: str,
        business_unit_id: str,
        owner_employee_id: str,
        tool_id: str,
        action_version: str,
        parameters: dict[str, Any],
        requisition_id: str,
        idempotency_key: str | None,
        correlation_id: str,
        _test_inject_failure_after_consume: bool = False,
    ) -> tuple[str, str, list[str]]:
        with self.transaction() as conn:
            approval = conn.execute(
                "SELECT status, row_version FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
            if not approval:
                return "", "", ["APPROVAL_NOT_FOUND"]
            if approval["status"] != "approved":
                return "", "", ["APPROVAL_NOT_APPROVED"]

            if idempotency_key:
                prior = conn.execute(
                    "SELECT entity_id, execution_id FROM nova_workflowexecution WHERE idempotency_key = ?",
                    (idempotency_key,),
                ).fetchone()
                if prior:
                    return prior["entity_id"], prior["execution_id"], ["IDEMPOTENT_REPLAY"]

            consumed = conn.execute(
                """
                UPDATE nova_approvalrequest
                SET status = 'consumed', row_version = row_version + 1
                WHERE approval_id = ? AND status = 'approved' AND row_version = ?
                """,
                (approval_id, approval["row_version"]),
            )
            if consumed.rowcount != 1:
                return "", "", ["APPROVAL_CONSUME_CONFLICT"]

            if _test_inject_failure_after_consume:
                raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")

            action_request_id = f"ACT-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO nova_actionrequest(
                    action_request_id, tool_id, action_version,
                    requester_employee_id, business_unit_id, owner_employee_id,
                    idempotency_key, parameters_json, status, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?)
                """,
                (
                    action_request_id,
                    tool_id,
                    action_version,
                    requester_employee_id,
                    business_unit_id,
                    owner_employee_id,
                    idempotency_key,
                    json.dumps(parameters, sort_keys=True),
                    _utc_now(),
                ),
            )

            conn.execute(
                """
                INSERT INTO nova_purchaserequisition(
                    requisition_id, action_request_id, approval_id,
                    item_id, quantity, cost_centre_id, amount_gbp_est,
                    requester_employee_id, business_unit_id, owner_employee_id,
                    status, correlation_id, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'submitted', ?, ?)
                """,
                (
                    requisition_id,
                    action_request_id,
                    approval_id,
                    item_id,
                    quantity,
                    cost_centre_id,
                    amount_gbp_est,
                    requester_employee_id,
                    business_unit_id,
                    owner_employee_id,
                    correlation_id,
                    _utc_now(),
                ),
            )
            execution_id = f"WFX-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO nova_workflowexecution(
                    execution_id, workflow_type, entity_id, status, approval_id,
                    idempotency_key, correlation_id, started_at_utc, completed_at_utc
                ) VALUES (?, 'procurement_requisition', ?, 'completed', ?, ?, ?, ?, ?)
                """,
                (
                    execution_id,
                    requisition_id,
                    approval_id,
                    idempotency_key,
                    correlation_id,
                    _utc_now(),
                    _utc_now(),
                ),
            )
            event_id = f"EVT-{uuid.uuid4().hex[:12]}"
            payload = {
                "requisition_id": requisition_id,
                "correlation_id": correlation_id,
                "integration_target": "dynamics_365_finance",
                "dynamics_po_persisted": False,
                "implementation_status": "planned_m14",
            }
            conn.execute(
                """
                INSERT INTO nova_integrationevent(
                    event_id, integration_target, event_type, correlation_id,
                    payload_json, dynamics_persisted, created_at_utc
                ) VALUES (?, 'dynamics_365_finance', 'procurement_requisition_ready', ?, ?, 0, ?)
                """,
                (event_id, correlation_id, json.dumps(payload, sort_keys=True), _utc_now()),
            )
            conn.execute(
                """
                INSERT INTO nova_auditrecord(audit_id, entity_logical_name, record_id,
                    actor_employee_id, operation, detail_json, created_at_utc)
                VALUES (?, 'nova_purchaserequisition', ?, ?, 'create', ?, ?)
                """,
                (
                    f"AUD-{uuid.uuid4().hex[:12]}",
                    requisition_id,
                    requester_employee_id,
                    json.dumps({"correlation_id": correlation_id, "approval_id": approval_id}),
                    _utc_now(),
                ),
            )
        return requisition_id, execution_id, []

    def list_audit_for_entity(self, record_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM nova_auditrecord WHERE record_id = ? ORDER BY created_at_utc",
                (record_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def integration_events_for_correlation(self, correlation_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM nova_integrationevent WHERE correlation_id = ?",
                (correlation_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_integration_events_pending_dynamics(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM nova_integrationevent
                WHERE dynamics_persisted = 0
                ORDER BY created_at_utc
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def mark_integration_event_persisted(self, event_id: str) -> bool:
        with self.transaction() as conn:
            updated = conn.execute(
                """
                UPDATE nova_integrationevent
                SET dynamics_persisted = 1
                WHERE event_id = ? AND dynamics_persisted = 0
                """,
                (event_id,),
            )
            return updated.rowcount == 1

    def get_service_request(self, service_request_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM nova_servicerequest WHERE service_request_id = ?",
                (service_request_id,),
            ).fetchone()
        return dict(row) if row else None

    def count_rows(self, table: str) -> int:
        allowed = {
            "nova_servicerequest",
            "nova_purchaserequisition",
            "nova_actionrequest",
            "nova_integrationevent",
            "nova_workflowexecution",
            "nova_auditrecord",
            "nova_approvalrequest",
        }
        if table not in allowed:
            raise ValueError(f"Table not allowed for count_rows: {table}")
        with self._connect() as conn:
            row = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
        return int(row["c"])