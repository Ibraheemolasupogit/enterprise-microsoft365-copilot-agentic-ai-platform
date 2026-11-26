"""Durable local Salesforce store — SQLite via stdlib."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from salesforce.reliability import sanitise_failure_detail
from salesforce.store.schema import DDL_STATEMENTS, SCHEMA_VERSION


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SalesforceDatabase:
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

    def seed_from_fixtures(self, fixtures: dict[str, Any]) -> None:
        now = _utc_now()
        with self.transaction() as conn:
            for acc in fixtures.get("accounts", []):
                conn.execute(
                    """
                    INSERT OR REPLACE INTO sf_account(
                        sf_account_id, name, dynamics_partner_id,
                        row_version, created_at_utc, updated_at_utc
                    ) VALUES (?, ?, ?, 1, ?, ?)
                    """,
                    (
                        acc["sf_account_id"],
                        acc["name"],
                        acc.get("dynamics_partner_id"),
                        now,
                        now,
                    ),
                )
            for con in fixtures.get("contacts", []):
                conn.execute(
                    """
                    INSERT OR REPLACE INTO sf_contact(
                        sf_contact_id, sf_account_id, name, row_version, created_at_utc
                    ) VALUES (?, ?, ?, 1, ?)
                    """,
                    (con["sf_contact_id"], con["sf_account_id"], con["name"], now),
                )
            for asset in fixtures.get("assets", []):
                conn.execute(
                    """
                    INSERT OR REPLACE INTO sf_asset(
                        sf_asset_id, external_device_ref, sf_account_id, name, row_version, created_at_utc
                    ) VALUES (?, ?, ?, ?, 1, ?)
                    """,
                    (
                        asset["sf_asset_id"],
                        asset["external_device_ref"],
                        asset["sf_account_id"],
                        asset["name"],
                        now,
                    ),
                )

    def get_account(self, sf_account_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sf_account WHERE sf_account_id = ?", (sf_account_id,)).fetchone()
        return dict(row) if row else None

    def get_case_by_external_id(self, external_case_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sf_case WHERE external_case_id = ?",
                (external_case_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_case(self, sf_case_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sf_case WHERE sf_case_id = ?", (sf_case_id,)).fetchone()
        return dict(row) if row else None

    def upsert_case(
        self,
        conn: sqlite3.Connection,
        *,
        external_case_id: str,
        sf_account_id: str,
        correlation_id: str,
        subject: str,
        status: str,
        priority: str,
        permitted_device_ref: str | None,
        service_summary: str,
        owner_partner_contact_id: str | None,
    ) -> tuple[str, bool]:
        existing = conn.execute(
            "SELECT sf_case_id, row_version FROM sf_case WHERE external_case_id = ?",
            (external_case_id,),
        ).fetchone()
        now = _utc_now()
        if existing:
            conn.execute(
                """
                UPDATE sf_case
                SET status = ?, priority = ?, service_summary = ?,
                    permitted_device_ref = ?, updated_at_utc = ?, row_version = row_version + 1
                WHERE external_case_id = ? AND row_version = ?
                """,
                (
                    status,
                    priority,
                    service_summary,
                    permitted_device_ref,
                    now,
                    external_case_id,
                    int(existing["row_version"]),
                ),
            )
            return str(existing["sf_case_id"]), True
        sf_case_id = f"SF-CASE-{uuid.uuid4().hex[:10].upper()}"
        conn.execute(
            """
            INSERT INTO sf_case(
                sf_case_id, external_case_id, sf_account_id, correlation_id,
                subject, status, priority, permitted_device_ref, service_summary,
                owner_partner_contact_id, row_version, sync_schema_version,
                created_at_utc, updated_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?, ?)
            """,
            (
                sf_case_id,
                external_case_id,
                sf_account_id,
                correlation_id,
                subject,
                status,
                priority,
                permitted_device_ref,
                service_summary,
                owner_partner_contact_id,
                now,
                now,
            ),
        )
        return sf_case_id, False

    def claim_outbox_consumption(
        self,
        conn: sqlite3.Connection,
        *,
        d365_outbound_event_id: str,
        correlation_id: str,
        idempotency_key: str,
    ) -> tuple[bool, dict[str, Any] | None]:
        row = conn.execute(
            "SELECT * FROM sf_outbox_consumption WHERE d365_outbound_event_id = ?",
            (d365_outbound_event_id,),
        ).fetchone()
        if row:
            return False, dict(row)
        try:
            conn.execute(
                """
                INSERT INTO sf_outbox_consumption(
                    d365_outbound_event_id, correlation_id, idempotency_key,
                    state, reason_codes_json, created_at_utc
                ) VALUES (?, ?, ?, 'processing', '[]', ?)
                """,
                (d365_outbound_event_id, correlation_id, idempotency_key, _utc_now()),
            )
            return True, None
        except sqlite3.IntegrityError:
            alt = conn.execute(
                "SELECT * FROM sf_outbox_consumption WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            return False, dict(alt) if alt else None

    def mark_outbox_sf_persisted(
        self,
        conn: sqlite3.Connection,
        *,
        d365_outbound_event_id: str,
        sf_case_id: str,
    ) -> None:
        conn.execute(
            """
            UPDATE sf_outbox_consumption
            SET state = 'sf_persisted', sf_case_id = ?, sf_persisted_at_utc = ?
            WHERE d365_outbound_event_id = ?
            """,
            (sf_case_id, _utc_now(), d365_outbound_event_id),
        )

    def mark_outbox_dynamics_ack(
        self,
        conn: sqlite3.Connection,
        *,
        d365_outbound_event_id: str,
    ) -> None:
        conn.execute(
            """
            UPDATE sf_outbox_consumption
            SET state = 'acknowledged', dynamics_ack_at_utc = ?
            WHERE d365_outbound_event_id = ?
            """,
            (_utc_now(), d365_outbound_event_id),
        )

    def record_integration_history(
        self,
        conn: sqlite3.Connection,
        *,
        direction: str,
        correlation_id: str,
        external_reference: str | None,
        operation: str,
        status: str,
        detail: dict[str, Any],
    ) -> str:
        history_id = f"SFH-{uuid.uuid4().hex[:12].upper()}"
        conn.execute(
            """
            INSERT INTO sf_integration_history(
                history_id, direction, correlation_id, external_reference,
                operation, status, detail_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                history_id,
                direction,
                correlation_id,
                external_reference,
                operation,
                status,
                json.dumps(detail, sort_keys=True),
                _utc_now(),
            ),
        )
        return history_id

    def claim_inbound_message(
        self,
        conn: sqlite3.Connection,
        *,
        inbound_message_id: str,
        partner_account_id: str,
        external_case_id: str,
        message_type: str,
        payload: dict[str, Any],
        message_sequence: int,
    ) -> tuple[bool, dict[str, Any] | None]:
        existing = conn.execute(
            """
            SELECT * FROM sf_inbound_message
            WHERE partner_account_id = ? AND inbound_message_id = ?
            """,
            (partner_account_id, inbound_message_id),
        ).fetchone()
        if existing:
            return False, dict(existing)
        conn.execute(
            """
            INSERT INTO sf_inbound_message(
                inbound_message_id, partner_account_id, external_case_id,
                message_type, payload_json, message_sequence,
                processed_state, reason_codes_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, 'received', '[]', ?)
            """,
            (
                inbound_message_id,
                partner_account_id,
                external_case_id,
                message_type,
                json.dumps(payload, sort_keys=True),
                message_sequence,
                _utc_now(),
            ),
        )
        return True, None

    def complete_inbound_message(
        self,
        conn: sqlite3.Connection,
        *,
        inbound_message_id: str,
        partner_account_id: str,
        processed_state: str,
        reason_codes: list[str],
    ) -> None:
        conn.execute(
            """
            UPDATE sf_inbound_message
            SET processed_state = ?, reason_codes_json = ?
            WHERE inbound_message_id = ? AND partner_account_id = ?
            """,
            (
                processed_state,
                json.dumps(reason_codes, sort_keys=True),
                inbound_message_id,
                partner_account_id,
            ),
        )

    def record_dead_letter(
        self,
        *,
        source_reference: str,
        correlation_id: str | None,
        failure_class: str,
        detail: dict[str, Any],
    ) -> str:
        dead_letter_id = f"DLQ-{uuid.uuid4().hex[:12].upper()}"
        safe_detail = sanitise_failure_detail(detail)
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO sf_dead_letter(
                    dead_letter_id, source_reference, correlation_id,
                    failure_class, detail_json, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    dead_letter_id,
                    source_reference,
                    correlation_id,
                    failure_class,
                    json.dumps(safe_detail, sort_keys=True),
                    _utc_now(),
                ),
            )
        return dead_letter_id

    def get_quarantine(self, source_reference: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sf_quarantine WHERE source_reference = ?",
                (source_reference,),
            ).fetchone()
        return dict(row) if row else None

    def count_rows(self, table: str) -> int:
        allowed = {
            "sf_account",
            "sf_contact",
            "sf_case",
            "sf_asset",
            "sf_external_service_request__c",
            "sf_case_activity__c",
            "sf_integration_history",
            "sf_outbox_consumption",
            "sf_inbound_message",
            "sf_dead_letter",
            "sf_quarantine",
            "sf_integration_retry_state",
            "sf_reconciliation_audit",
        }
        if table not in allowed:
            raise ValueError(f"Table not allowed: {table}")
        with self._connect() as conn:
            row = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
        return int(row["c"])

    def list_integration_history(self, correlation_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM sf_integration_history
                WHERE correlation_id = ? ORDER BY created_at_utc
                """,
                (correlation_id,),
            ).fetchall()
        return [dict(r) for r in rows]