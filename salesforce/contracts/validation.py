"""Contract validation for M15 Salesforce entities and integration envelopes."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from salesforce.paths import ENTITY_CONTRACTS


@dataclass
class ValidationResult:
    valid: bool
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"valid": self.valid, "reason_codes": self.reason_codes}


class SalesforceContractValidator:
    def __init__(self, contracts_path: Path | None = None) -> None:
        self._contracts = json.loads((contracts_path or ENTITY_CONTRACTS).read_text(encoding="utf-8"))

    def validate_outbound_event(self, payload: dict[str, Any]) -> ValidationResult:
        req = self._contracts["outbound_event_contract"]["required_fields"]
        missing = [f for f in req if f not in payload]
        if missing:
            return ValidationResult(False, ["MISSING_FIELDS"] + missing)
        if payload.get("integration_target") != "salesforce_service_cloud":
            return ValidationResult(False, ["INVALID_INTEGRATION_TARGET"])
        return ValidationResult(True, ["VALID"])

    def validate_case_record(self, record: dict[str, Any], *, custom: bool = False) -> ValidationResult:
        key = "External_Service_Request__c" if custom else "Case"
        bucket = self._contracts["custom_objects" if custom else "standard_objects"]
        spec = bucket[key]
        missing = [f for f in spec["required_fields"] if f not in record]
        if missing:
            return ValidationResult(False, ["MISSING_FIELDS"] + missing)
        return ValidationResult(True, ["VALID"])