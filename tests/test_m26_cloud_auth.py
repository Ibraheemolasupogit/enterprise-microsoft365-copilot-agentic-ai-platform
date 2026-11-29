"""M26 cloud authentication and agent runtime tests."""

from __future__ import annotations

import base64
import json
import unittest

from extensions.custom_app.app import NovaCustomExtensionApp
from extensions.custom_app.cloud_auth import RuntimeAuthenticator


def _principal(role: str) -> str:
    payload = {
        "auth_typ": "aad",
        "claims": [{"typ": "roles", "val": role}],
    }
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")


class M26CloudAuthTests(unittest.TestCase):
    def test_fixture_rejected_in_cloud_mode(self) -> None:
        auth = RuntimeAuthenticator(runtime_mode="cloud")
        result = auth.authenticate({"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"})
        self.assertFalse(result.ok)
        self.assertIn("FIXTURE_TOKEN_REJECTED_CLOUD_MODE", result.reason_codes)

    def test_entra_role_mapping_cloud(self) -> None:
        auth = RuntimeAuthenticator(runtime_mode="cloud")
        headers = {"X-MS-CLIENT-PRINCIPAL": _principal("Nova.Helpdesk")}
        result = auth.authenticate(headers)
        self.assertTrue(result.ok)
        self.assertEqual(result.identity.employee_id, "STAFF-SYN-00005")
        self.assertTrue(auth.may_approve(result.identity))

    def test_health_without_auth(self) -> None:
        app = NovaCustomExtensionApp()
        status, body = app.handle_request("GET", "/healthz", {}, None)
        self.assertEqual(status, 200)
        self.assertEqual(body.get("status"), "alive")

    def test_agent_chat_requires_auth(self) -> None:
        app = NovaCustomExtensionApp()
        status, _ = app.handle_request(
            "POST",
            "/v1/agent/chat",
            {},
            b'{"message":"device compliance"}',
        )
        self.assertEqual(status, 401)

    def test_agent_chat_local_fixture(self) -> None:
        app = NovaCustomExtensionApp()
        headers = {"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"}
        status, body = app.handle_request(
            "POST",
            "/v1/agent/chat",
            headers,
            json.dumps({"message": "What is the compliance status of my assigned device?"}).encode(),
        )
        self.assertEqual(status, 200)
        self.assertTrue(body.get("deterministic"))
        self.assertTrue(body.get("reply"))


if __name__ == "__main__":
    unittest.main()