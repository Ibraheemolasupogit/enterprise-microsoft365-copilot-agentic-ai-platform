"""Durable local Dynamics 365 operations store — SQLite via stdlib."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from dynamics365.store.schema import DDL_STATEMENTS, SCHEMA_VERSION


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DynamicsDatabase:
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

    def seed_inventory_from_catalog(self, catalog: list[dict[str, Any]]) -> None:
        with self.transaction() as conn:
            for item in catalog:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO d365_inventory_item(
                        item_id, display_name, category, warehouse_id,
                        quantity_on_hand, reorder_level, unit_cost_minor_gbp, row_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        item["item_id"],
                        item["display_name"],
                        item["category"],
                        item["warehouse_id"],
                        int(item["quantity_on_hand"]),
                        int(item.get("reorder_level", 0)),
                        int(item["unit_cost_minor_gbp"]),
                    ),
                )

    def seed_finance_budgets(self, budgets: list[dict[str, Any]]) -> None:
        with self.transaction() as conn:
            for b in budgets:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO d365_finance_budget_line(
                        cost_centre_id, annual_budget_minor_gbp,
                        committed_minor_gbp, spent_minor_gbp, row_version
                    ) VALUES (?, ?, ?, ?, 1)
                    """,
                    (
                        b["cost_centre_id"],
                        int(b["annual_budget_minor_gbp"]),
                        int(b.get("committed_minor_gbp", 0)),
                        int(b.get("spent_minor_gbp", 0)),
                    ),
                )

    def get_inventory_item(self, item_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM d365_inventory_item WHERE item_id = ?",
                (item_id,),
            ).fetchone()
        return dict(row) if row else None

    def inventory_row_version(self, item_id: str) -> int | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT row_version FROM d365_inventory_item WHERE item_id = ?",
                (item_id,),
            ).fetchone()
        return int(row["row_version"]) if row else None

    def adjust_inventory(
        self,
        conn: sqlite3.Connection,
        *,
        item_id: str,
        delta: int,
        expected_row_version: int,
    ) -> tuple[bool, list[str], int | None]:
        updated = conn.execute(
            """
            UPDATE d365_inventory_item
            SET quantity_on_hand = quantity_on_hand + ?,
                row_version = row_version + 1
            WHERE item_id = ? AND row_version = ?
            """,
            (delta, item_id, expected_row_version),
        )
        if updated.rowcount != 1:
            return False, ["INVENTORY_CONCURRENCY_CONFLICT"], None
        row = conn.execute(
            "SELECT quantity_on_hand, row_version FROM d365_inventory_item WHERE item_id = ?",
            (item_id,),
        ).fetchone()
        if row and int(row["quantity_on_hand"]) < 0:
            raise RuntimeError("INVENTORY_NEGATIVE")
        return True, [], int(row["row_version"]) if row else None

    def claim_m13_consumption(self, conn: sqlite3.Connection, m13_event_id: str) -> bool:
        try:
            conn.execute(
                """
                INSERT INTO d365_integration_consumption(
                    m13_event_id, correlation_id, consumed_at_utc
                ) VALUES (?, '', ?)
                """,
                (m13_event_id, _utc_now()),
            )
            return True
        except sqlite3.IntegrityError:
            return False

    def complete_m13_consumption(
        self,
        conn: sqlite3.Connection,
        *,
        m13_event_id: str,
        correlation_id: str,
        case_id: str,
    ) -> None:
        conn.execute(
            """
            UPDATE d365_integration_consumption
            SET correlation_id = ?, case_id = ?
            WHERE m13_event_id = ?
            """,
            (correlation_id, case_id, m13_event_id),
        )

    def get_case(self, case_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM d365_case WHERE case_id = ?", (case_id,)).fetchone()
        return dict(row) if row else None

    def get_workorder(self, work_order_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM d365_workorder WHERE work_order_id = ?",
                (work_order_id,),
            ).fetchone()
        return dict(row) if row else None

    def claim_requisition_execution(
        self,
        conn: sqlite3.Connection,
        *,
        source_requisition_id: str,
        po_id: str,
        correlation_id: str,
    ) -> tuple[bool, str | None]:
        try:
            conn.execute(
                """
                INSERT INTO d365_procurement_requisition_execution(
                    source_requisition_id, po_id, correlation_id, created_at_utc
                ) VALUES (?, ?, ?, ?)
                """,
                (source_requisition_id, po_id, correlation_id, _utc_now()),
            )
            return True, None
        except sqlite3.IntegrityError:
            row = conn.execute(
                """
                SELECT po_id FROM d365_procurement_requisition_execution
                WHERE source_requisition_id = ?
                """,
                (source_requisition_id,),
            ).fetchone()
            if row:
                return False, row["po_id"]
            return False, None

    def claim_finance_po_commit(
        self,
        conn: sqlite3.Connection,
        *,
        po_id: str,
        cost_centre_id: str,
        amount_minor_gbp: int,
    ) -> tuple[bool, int | None]:
        try:
            conn.execute(
                """
                INSERT INTO d365_finance_po_commit(
                    po_id, cost_centre_id, amount_minor_gbp, created_at_utc
                ) VALUES (?, ?, ?, ?)
                """,
                (po_id, cost_centre_id, amount_minor_gbp, _utc_now()),
            )
            return True, amount_minor_gbp
        except sqlite3.IntegrityError:
            row = conn.execute(
                "SELECT amount_minor_gbp FROM d365_finance_po_commit WHERE po_id = ?",
                (po_id,),
            ).fetchone()
            if row:
                return False, int(row["amount_minor_gbp"])
            return False, None

    def get_case_by_source_event(self, source_event_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM d365_case WHERE source_event_id = ?",
                (source_event_id,),
            ).fetchone()
        return dict(row) if row else None

    def insert_audit(
        self,
        conn: sqlite3.Connection,
        *,
        entity_logical_name: str,
        record_id: str,
        actor_employee_id: str,
        operation: str,
        detail: dict[str, Any],
    ) -> None:
        conn.execute(
            """
            INSERT INTO d365_auditrecord(
                audit_id, entity_logical_name, record_id,
                actor_employee_id, operation, detail_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"AUD-{uuid.uuid4().hex[:12]}",
                entity_logical_name,
                record_id,
                actor_employee_id,
                operation,
                json.dumps(detail, sort_keys=True),
                _utc_now(),
            ),
        )

    def list_unacknowledged_outbound_events(self, *, event_type: str = "salesforce_case_sync") -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT e.*
                FROM d365_outbound_event e
                LEFT JOIN d365_outbound_consumption c ON c.outbound_event_id = e.event_id
                WHERE e.event_type = ?
                  AND (c.outbound_event_id IS NULL OR c.state != 'acknowledged')
                ORDER BY e.created_at_utc
                """,
                (event_type,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_outbound_consumption(self, outbound_event_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM d365_outbound_consumption WHERE outbound_event_id = ?",
                (outbound_event_id,),
            ).fetchone()
        return dict(row) if row else None

    def claim_outbound_consumption(
        self,
        conn: sqlite3.Connection,
        *,
        outbound_event_id: str,
        correlation_id: str,
        d365_case_id: str,
        idempotency_key: str,
    ) -> tuple[bool, dict[str, Any] | None]:
        row = conn.execute(
            "SELECT * FROM d365_outbound_consumption WHERE outbound_event_id = ?",
            (outbound_event_id,),
        ).fetchone()
        if row:
            return False, dict(row)
        try:
            conn.execute(
                """
                INSERT INTO d365_outbound_consumption(
                    outbound_event_id, correlation_id, d365_case_id, state,
                    reason_codes_json, idempotency_key, created_at_utc
                ) VALUES (?, ?, ?, 'processing', '[]', ?, ?)
                """,
                (outbound_event_id, correlation_id, d365_case_id, idempotency_key, _utc_now()),
            )
            return True, None
        except sqlite3.IntegrityError:
            alt = conn.execute(
                "SELECT * FROM d365_outbound_consumption WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            return False, dict(alt) if alt else None

    def mark_outbound_sf_persisted(
        self,
        conn: sqlite3.Connection,
        *,
        outbound_event_id: str,
        sf_case_id: str,
    ) -> None:
        conn.execute(
            """
            UPDATE d365_outbound_consumption
            SET state = 'sf_persisted', sf_case_id = ?, sf_persisted_at_utc = ?
            WHERE outbound_event_id = ?
            """,
            (sf_case_id, _utc_now(), outbound_event_id),
        )

    def mark_outbound_acknowledged(
        self,
        conn: sqlite3.Connection,
        *,
        outbound_event_id: str,
    ) -> None:
        conn.execute(
            """
            UPDATE d365_outbound_consumption
            SET state = 'acknowledged', acknowledged_at_utc = ?
            WHERE outbound_event_id = ?
            """,
            (_utc_now(), outbound_event_id),
        )

    def get_partner_snapshot(self, case_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM d365_partner_field_snapshot WHERE case_id = ?",
                (case_id,),
            ).fetchone()
        return dict(row) if row else None

    def count_rows(self, table: str) -> int:
        allowed = {
            "d365_case",
            "d365_workorder",
            "d365_inventory_item",
            "d365_inventory_reservation",
            "d365_procurement_order",
            "d365_finance_budget_line",
            "d365_finance_invoice_match",
            "d365_integration_consumption",
            "d365_outbound_event",
            "d365_outbound_consumption",
            "d365_partner_field_snapshot",
            "d365_auditrecord",
            "d365_finance_po_commit",
            "d365_goods_receipt",
            "d365_customer_feedback",
        }
        if table not in allowed:
            raise ValueError(f"Table not allowed for count_rows: {table}")
        with self._connect() as conn:
            row = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
        return int(row["c"])

    def list_audit_for_entity(self, record_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM d365_auditrecord WHERE record_id = ? ORDER BY created_at_utc",
                (record_id,),
            ).fetchall()
        return [dict(r) for r in rows]