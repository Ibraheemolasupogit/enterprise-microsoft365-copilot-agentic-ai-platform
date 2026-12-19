"""M29A — synthetic cloud authentication reproduction probes (not live Azure evidence)."""

from __future__ import annotations

import base64
import json
import os
import unittest
from unittest import mock

from extensions.custom_app.app import NovaCustomExtensionApp
from extensions.custom_app.cloud_auth import RuntimeAuthenticator


def _principal_b64(
    *,
    roles: list[str] | None = None,
    role_claim_typ: str = "roles",
    extra_claims: list[dict[str, str]] | None = None,
) -> str:
    claims: list[dict[str, str]] = list(extra_claims or [])
    for role in roles or []:
        claims.append({"typ": role_claim_typ, "val": role})
    payload = {"auth_typ": "aad", "claims": claims}
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


class M29ACloudAuthInvestigationProbes(unittest.TestCase):
    """Documents observed behaviour of the current implementation under synthetic inputs."""

    def setUp(self) -> None:
        self.auth = RuntimeAuthenticator(runtime_mode="cloud")

    def _probe(self, headers: dict[str, str]) -> list[str]:
        return self.auth.authenticate(headers).reason_codes

    def test_canonical_header_casing_accepted(self) -> None:
        headers = {"X-MS-CLIENT-PRINCIPAL": _principal_b64(roles=["Nova.Employee"])}
        result = self.auth.authenticate(headers)
        self.assertTrue(result.ok)

    def test_lowercase_header_casing_returns_cloud_auth_required(self) -> None:
        headers = {"x-ms-client-principal": _principal_b64(roles=["Nova.Employee"])}
        result = self.auth.authenticate(headers)
        self.assertFalse(result.ok)
        self.assertEqual(["CLOUD_AUTHENTICATION_REQUIRED"], result.reason_codes)

    def test_mixed_case_title_header_returns_cloud_auth_required(self) -> None:
        headers = {"X-Ms-Client-Principal": _principal_b64(roles=["Nova.Employee"])}
        result = self.auth.authenticate(headers)
        self.assertFalse(result.ok)
        self.assertIn("CLOUD_AUTHENTICATION_REQUIRED", result.reason_codes)

    def test_uri_qualified_role_claim_unmapped(self) -> None:
        role_uri = "http://schemas.microsoft.com/ws/2008/06/identity/claims/role"
        headers = {
            "X-MS-CLIENT-PRINCIPAL": _principal_b64(
                roles=["Nova.Employee"],
                role_claim_typ=role_uri,
            )
        }
        result = self.auth.authenticate(headers)
        self.assertFalse(result.ok)
        self.assertEqual(["UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY"], result.reason_codes)

    def test_repeated_roles_claims_only_last_retained(self) -> None:
        """Dict compaction drops earlier roles claims — Easy Auth sends multiple typ=roles entries."""
        payload = {
            "auth_typ": "aad",
            "claims": [
                {"typ": "roles", "val": "Nova.Employee"},
                {"typ": "roles", "val": "Nova.UnmappedRole"},
            ],
        }
        b64 = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        result = self.auth.authenticate({"X-MS-CLIENT-PRINCIPAL": b64})
        self.assertFalse(result.ok)
        self.assertEqual(["UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY"], result.reason_codes)

    def test_repeated_roles_claims_first_wins_if_last_is_mapped(self) -> None:
        payload = {
            "auth_typ": "aad",
            "claims": [
                {"typ": "roles", "val": "Nova.UnmappedRole"},
                {"typ": "roles", "val": "Nova.Helpdesk"},
            ],
        }
        b64 = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        result = self.auth.authenticate({"X-MS-CLIENT-PRINCIPAL": b64})
        self.assertTrue(result.ok)
        self.assertEqual("STAFF-SYN-00005", result.identity.employee_id)

    def test_missing_principal_malformed_and_empty_roles(self) -> None:
        self.assertEqual(["CLOUD_AUTHENTICATION_REQUIRED"], self._probe({}))
        self.assertEqual(["INVALID_CLIENT_PRINCIPAL"], self._probe({"X-MS-CLIENT-PRINCIPAL": "%%%"}))
        self.assertEqual(
            ["UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY"],
            self._probe({"X-MS-CLIENT-PRINCIPAL": _principal_b64(roles=[])}),
        )

    def test_fixture_bearer_rejected_in_cloud_mode(self) -> None:
        codes = self._probe({"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"})
        self.assertEqual(["FIXTURE_TOKEN_REJECTED_CLOUD_MODE"], codes)

    def test_forged_principal_accepted_without_easy_auth_boundary(self) -> None:
        headers = {"X-MS-CLIENT-PRINCIPAL": _principal_b64(roles=["Nova.Employee"])}
        result = self.auth.authenticate(headers)
        self.assertTrue(result.ok)

    def test_canonical_key_wins_when_both_casings_present(self) -> None:
        good = _principal_b64(roles=["Nova.Employee"])
        bad = _principal_b64(roles=["Nova.UnmappedRole"])
        result = self.auth.authenticate(
            {
                "X-MS-CLIENT-PRINCIPAL": good,
                "x-ms-client-principal": bad,
            }
        )
        self.assertTrue(result.ok)

    def test_http_handler_dict_headers_lowercase_breaks_auth(self) -> None:
        from http.client import parse_headers
        import io

        b64 = _principal_b64(roles=["Nova.Employee"])
        headers_msg = parse_headers(io.BytesIO(f"x-ms-client-principal: {b64}\r\n\r\n".encode()))
        handler_dict = dict(headers_msg)
        result = self.auth.authenticate(handler_dict)
        self.assertFalse(result.ok)
        self.assertEqual(["CLOUD_AUTHENTICATION_REQUIRED"], result.reason_codes)

    def test_cloud_dashboard_ui_session_ignores_platform_principal(self) -> None:
        with mock.patch.dict(os.environ, {"NOVA_RUNTIME_MODE": "cloud"}, clear=False):
            app = NovaCustomExtensionApp()
            principal = _principal_b64(roles=["Nova.Employee"])
            authenticated, *_rest = app._session_context("")
            self.assertFalse(authenticated)
            status, _ = app.handle_request(
                "GET",
                "/v1/operations/dashboard",
                {"X-MS-CLIENT-PRINCIPAL": principal},
                None,
            )
            self.assertEqual(200, status)
            status_ui, _, html = app.handle_ui_get("", section="overview")
            self.assertEqual(200, status_ui)
            self.assertIn("Cloud mode: authenticate via Entra", html)


if __name__ == "__main__":
    unittest.main()