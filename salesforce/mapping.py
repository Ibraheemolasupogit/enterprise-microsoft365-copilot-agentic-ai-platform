"""Dynamics-to-Salesforce and partner payload mapping."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.paths import DATA_DIR, REPO_ROOT


@dataclass
class OutboundCaseMapping:
    status: str
    reason_codes: list[str]
    payload: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "payload": self.payload,
        }


class DynamicsToSalesforceMapper:
    def __init__(self) -> None:
        self._mappings = json.loads((DATA_DIR / "field_mappings.json").read_text(encoding="utf-8"))
        self._status_map = self._mappings["status_translation"]
        self._authz = SalesforceAuthorizationEngine()
        canonical = json.loads((REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json").read_text(encoding="utf-8"))
        mapping_row = canonical["external_integration"]["cross_platform_mappings"][0]
        self._default_partner_account = mapping_row["salesforce_account_id"]

    def map_outbound_event(
        self,
        *,
        event_payload: dict[str, Any],
        d365_case: dict[str, Any] | None,
        partner_account_id: str | None = None,
    ) -> OutboundCaseMapping:
        required = {"case_id", "correlation_id", "title", "status", "requester_employee_id"}
        if not required.issubset(event_payload.keys()):
            return OutboundCaseMapping("failed", ["OUTBOUND_CONTRACT_INCOMPLETE"])

        partner = partner_account_id or self._default_partner_account
        priority = (d365_case or {}).get("priority", "normal")
        device_id = event_payload.get("device_id")
        status_raw = event_payload.get("status", "active")
        sf_status = self._status_map.get(status_raw, "Open")

        candidate = {
            "external_case_id": event_payload["case_id"],
            "correlation_id": event_payload["correlation_id"],
            "subject": event_payload["title"],
            "status": sf_status,
            "priority": priority,
            "permitted_device_ref": device_id,
            "service_summary": f"Synthetic partner sync for {event_payload['title']}",
            "sf_account_id": partner,
        }

        minimised: dict[str, Any] = {}
        for key, value in candidate.items():
            decision = self._authz.authorize_outbound_field(key if key != "subject" else "subject")
            if not decision.permitted:
                return OutboundCaseMapping("failed", decision.reason_codes)
            if value is not None:
                minimised[key] = value

        denied_keys = set(self._mappings.get("denied_inbound_fields", []))
        for key in event_payload:
            if key in denied_keys or key in ("employee_email", "employee_salary", "clinical_record"):
                return OutboundCaseMapping("failed", ["SENSITIVE_FIELD_LEAKAGE_BLOCKED"])

        allowlisted = set(self._authz._outbound_allowlist)
        if not set(minimised.keys()).issubset(allowlisted):
            return OutboundCaseMapping("failed", ["OUTBOUND_PAYLOAD_NOT_ALLOWLISTED"])

        return OutboundCaseMapping("success", ["MAPPED"], minimised)