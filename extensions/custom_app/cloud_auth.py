"""Local fixture vs cloud Entra authentication — fail-closed in cloud mode."""

from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from extensions.custom_app.auth import AppAuthResult, AppIdentity, CustomAppAuthenticator
from extensions.custom_app.runtime_settings import load_runtime_settings
from extensions.paths import DATA_DIR


@dataclass
class RuntimeAuthContext:
    mode: str
    entra_configured: bool


class RuntimeAuthenticator:
    """Fixture tokens permitted only in local mode; cloud mode uses platform principal headers."""

    def __init__(
        self,
        *,
        fixtures_path: Path | None = None,
        entra_mapping_path: Path | None = None,
        runtime_mode: str | None = None,
    ) -> None:
        settings = load_runtime_settings()
        self._mode = runtime_mode or settings.mode
        self._fixture_auth = CustomAppAuthenticator(fixtures_path)
        mapping_path = entra_mapping_path or (DATA_DIR / "entra_identity_mapping.json")
        self._entra = json.loads(mapping_path.read_text(encoding="utf-8"))
        self._headers = self._entra.get("headers", {})
        self._roles_by_value = {
            row["entra_role_value"]: row for row in self._entra.get("application_roles", [])
        }
        self._entra_configured = bool(os.environ.get("NOVA_ENTRA_AUTH_ENABLED", "0") == "1" or self._mode == "cloud")

    def context(self) -> RuntimeAuthContext:
        return RuntimeAuthContext(mode=self._mode, entra_configured=self._entra_configured)

    def authenticate(self, headers: dict[str, str]) -> AppAuthResult:
        correlation_id = headers.get(self._entra.get("headers", {}).get("correlation_id", "X-Correlation-Id"))
        if self._mode == "cloud":
            return self._authenticate_cloud(headers, correlation_id)
        return self._fixture_auth.authenticate(headers)

    def authenticate_fixture_for_local_ui(self, headers: dict[str, str]) -> AppAuthResult:
        if self._mode == "cloud":
            return AppAuthResult(False, None, ["FIXTURE_AUTH_DISABLED_IN_CLOUD_MODE"], None)
        return self._fixture_auth.authenticate(headers)

    def _authenticate_cloud(self, headers: dict[str, str], correlation_id: str | None) -> AppAuthResult:
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if auth_header.startswith("Bearer "):
            token = auth_header.removeprefix("Bearer ").strip()
            if token.startswith("FIXTURE-"):
                return AppAuthResult(False, None, ["FIXTURE_TOKEN_REJECTED_CLOUD_MODE"], correlation_id)
            return AppAuthResult(False, None, ["CLOUD_BEARER_JWT_NOT_CONFIGURED_M27"], correlation_id)

        principal_b64 = headers.get(self._headers.get("client_principal", "X-MS-CLIENT-PRINCIPAL"))
        if not principal_b64:
            if not self._entra_configured and os.environ.get("NOVA_CLOUD_AUTH_TEST_PRINCIPAL"):
                principal_b64 = os.environ["NOVA_CLOUD_AUTH_TEST_PRINCIPAL"]
            else:
                return AppAuthResult(False, None, ["CLOUD_AUTHENTICATION_REQUIRED"], correlation_id)

        try:
            principal = json.loads(base64.b64decode(principal_b64))
        except (json.JSONDecodeError, ValueError):
            return AppAuthResult(False, None, ["INVALID_CLIENT_PRINCIPAL"], correlation_id)

        claims = {c["typ"]: c["val"] for c in principal.get("claims", []) if isinstance(c, dict)}
        roles = claims.get("roles") or principal.get("roles") or []
        if isinstance(roles, str):
            roles = [roles]

        mapped: dict[str, Any] | None = None
        for role_value in roles:
            if role_value in self._roles_by_value:
                mapped = self._roles_by_value[role_value]
                break

        if not mapped:
            return AppAuthResult(False, None, ["UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY"], correlation_id)

        spoof = headers.get(self._fixture_auth._headers.get("initiating_user", "X-NOVA-Initiating-User"))
        if spoof and spoof != mapped.get("employee_id"):
            return AppAuthResult(False, None, ["IDENTITY_SPOOFING_DENIED"], correlation_id)

        identity = AppIdentity(
            employee_id=mapped.get("employee_id"),
            concierge_role_id=mapped.get("concierge_role_id"),
            analytical_role_id=mapped.get("analytical_role_id"),
            identity_kind="entra_user",
            fixture_token="",
            service_principal_id=claims.get("oid") or principal.get("userId"),
        )
        return AppAuthResult(True, identity, [], correlation_id)

    def may_approve(self, identity: AppIdentity) -> bool:
        if self._mode == "local":
            return identity.concierge_role_id in {"ROLE-HELPDESK", "ROLE-SERVICE-DESK-LEAD"}
        for row in self._entra.get("application_roles", []):
            if row.get("employee_id") == identity.employee_id:
                return bool(row.get("may_approve_human_operations"))
        return False