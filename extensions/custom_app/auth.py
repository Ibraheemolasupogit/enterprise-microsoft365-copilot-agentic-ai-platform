"""Synthetic authentication for M18 custom application."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from extensions.paths import DATA_DIR


@dataclass
class AppIdentity:
    employee_id: str | None
    concierge_role_id: str | None
    analytical_role_id: str | None
    identity_kind: str
    fixture_token: str
    service_principal_id: str | None = None

    def to_audit_dict(self) -> dict[str, Any]:
        return {
            "employee_id": self.employee_id,
            "concierge_role_id": self.concierge_role_id,
            "analytical_role_id": self.analytical_role_id,
            "identity_kind": self.identity_kind,
            "service_principal_id": self.service_principal_id,
        }


@dataclass
class AppAuthResult:
    ok: bool
    identity: AppIdentity | None
    reason_codes: list[str]
    correlation_id: str | None = None


class CustomAppAuthenticator:
    def __init__(self, fixtures_path: Path | None = None) -> None:
        path = fixtures_path or (DATA_DIR / "auth_fixtures.json")
        config = json.loads(path.read_text(encoding="utf-8"))
        self._fixtures = {row["fixture_token"]: row for row in config["identities"]}
        self._headers = config["headers"]

    def authenticate(self, headers: dict[str, str]) -> AppAuthResult:
        auth = headers.get("Authorization", headers.get("authorization", ""))
        correlation_id = headers.get(self._headers.get("correlation_id", "X-Correlation-Id"))
        if not auth.startswith("Bearer "):
            return AppAuthResult(False, None, ["AUTHENTICATION_REQUIRED"], correlation_id)

        token = auth.removeprefix("Bearer ").strip()
        fixture = self._fixtures.get(token)
        if not fixture:
            return AppAuthResult(False, None, ["UNKNOWN_FIXTURE_TOKEN"], correlation_id)

        employee_id = fixture.get("employee_id")
        initiating_header = headers.get(self._headers.get("initiating_user", "X-NOVA-Initiating-User"))
        if initiating_header and fixture.get("employee_id") and initiating_header != fixture.get("employee_id"):
            return AppAuthResult(False, None, ["IDENTITY_SPOOFING_DENIED"], correlation_id)

        if fixture.get("requires_initiating_user_header"):
            if not initiating_header:
                return AppAuthResult(False, None, ["INITIATING_USER_HEADER_REQUIRED"], correlation_id)
            employee_id = initiating_header

        if employee_id and fixture.get("employee_id") and employee_id != fixture.get("employee_id"):
            return AppAuthResult(False, None, ["IDENTITY_SPOOFING_DENIED"], correlation_id)

        identity = AppIdentity(
            employee_id=employee_id,
            concierge_role_id=fixture.get("concierge_role_id"),
            analytical_role_id=fixture.get("analytical_role_id"),
            identity_kind=fixture.get("identity_kind", "initiating_user"),
            fixture_token=token,
            service_principal_id=fixture.get("service_principal_id"),
        )
        return AppAuthResult(True, identity, [], correlation_id)