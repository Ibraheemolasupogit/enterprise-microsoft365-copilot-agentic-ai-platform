"""Local SQLite Salesforce provider implementation."""

from __future__ import annotations

import uuid
from typing import Any

from salesforce.provider.interface import ProviderUpsertResult, SalesforceProvider
from salesforce.store.database import SalesforceDatabase


class SqliteSalesforceProvider(SalesforceProvider):
    def __init__(
        self,
        database: SalesforceDatabase,
        *,
        transient_failures_before_success: int = 0,
    ) -> None:
        self._db = database
        self._transient_remaining = transient_failures_before_success

    def lookup_partner_account(self, sf_account_id: str) -> dict[str, Any] | None:
        return self._db.get_account(sf_account_id)

    def upsert_case_by_external_id(self, mapped_payload: dict[str, Any]) -> ProviderUpsertResult:
        if self._transient_remaining > 0:
            self._transient_remaining -= 1
            return ProviderUpsertResult("failed", ["PROVIDER_UNAVAILABLE_TRANSIENT"])
        account = self.lookup_partner_account(str(mapped_payload["sf_account_id"]))
        if not account:
            return ProviderUpsertResult("failed", ["PARTNER_ACCOUNT_NOT_FOUND"])
        with self._db.transaction() as conn:
            sf_case_id, replay = self._db.upsert_case(
                conn,
                external_case_id=str(mapped_payload["external_case_id"]),
                sf_account_id=str(mapped_payload["sf_account_id"]),
                correlation_id=str(mapped_payload["correlation_id"]),
                subject=str(mapped_payload["subject"]),
                status=str(mapped_payload["status"]),
                priority=str(mapped_payload.get("priority", "normal")),
                permitted_device_ref=mapped_payload.get("permitted_device_ref"),
                service_summary=str(mapped_payload.get("service_summary", "")),
                owner_partner_contact_id=None,
            )
            record_id = f"ESR-{uuid.uuid4().hex[:10].upper()}"
            conn.execute(
                """
                INSERT OR IGNORE INTO sf_external_service_request__c(
                    record_id, sf_case_id, external_case_id, correlation_id,
                    request_status, row_version, created_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, ?, 1, datetime('now'), datetime('now'))
                """,
                (
                    record_id,
                    sf_case_id,
                    mapped_payload["external_case_id"],
                    mapped_payload["correlation_id"],
                    mapped_payload["status"],
                ),
            )
        return ProviderUpsertResult(
            "success",
            ["UPSERTED"],
            sf_case_id=sf_case_id,
            idempotent_replay=replay,
        )