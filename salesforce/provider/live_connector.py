"""Explicitly disabled live Salesforce API boundary — no credentials or HTTP calls."""

from __future__ import annotations

from typing import Any

from salesforce.provider.interface import ProviderUpsertResult, SalesforceProvider


class LiveSalesforceConnector(SalesforceProvider):
    """Design-only stub; instantiation is allowed but every operation is blocked."""

    ENABLED = False

    def __init__(self) -> None:
        if LiveSalesforceConnector.ENABLED:
            raise RuntimeError("Live Salesforce connector is not authorised in this repository.")

    def lookup_partner_account(self, sf_account_id: str) -> dict[str, Any] | None:
        return None

    def upsert_case_by_external_id(self, mapped_payload: dict[str, Any]) -> ProviderUpsertResult:
        return ProviderUpsertResult("blocked", ["LIVE_SALESFORCE_DISABLED"])