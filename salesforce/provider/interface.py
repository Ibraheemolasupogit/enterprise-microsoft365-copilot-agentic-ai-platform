"""Salesforce provider interface — separate from local persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ProviderUpsertResult:
    status: str
    reason_codes: list[str]
    sf_case_id: str | None = None
    idempotent_replay: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "sf_case_id": self.sf_case_id,
            "idempotent_replay": self.idempotent_replay,
        }


class SalesforceProvider(ABC):
    @abstractmethod
    def upsert_case_by_external_id(self, mapped_payload: dict[str, Any]) -> ProviderUpsertResult:
        raise NotImplementedError

    @abstractmethod
    def lookup_partner_account(self, sf_account_id: str) -> dict[str, Any] | None:
        raise NotImplementedError