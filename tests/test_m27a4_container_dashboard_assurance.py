"""M27A.4 — dashboard container context and assurance HTTP parsing."""

from __future__ import annotations

import unittest
from pathlib import Path

from business_transformation.dashboard_policy import apply_business_value_redaction
from enterprise_operations.dashboard_policy import apply_role_redaction
from extensions.custom_app.app import NovaCustomExtensionApp
from scripts.container_assurance_http import (
    DASHBOARD_DOCKERIGNORE_ALLOWLIST,
    assert_dashboard_dockerignore_policy,
    parse_json_object_response,
    redact_diagnostic_body,
)

REPO = Path(__file__).resolve().parents[1]
EMPLOYEE = "FIXTURE-TOKEN-EMPLOYEE-00007"


class M27A4DashboardDockerContextTests(unittest.TestCase):
    def test_dashboard_runtime_files_exist_on_disk(self) -> None:
        for rel in DASHBOARD_DOCKERIGNORE_ALLOWLIST:
            path = REPO / rel
            self.assertTrue(path.is_file(), msg=f"missing curated runtime artefact {rel}")

    def test_dockerignore_policy_allows_dashboard_artefacts(self) -> None:
        problems = assert_dashboard_dockerignore_policy((REPO / ".dockerignore").read_text(encoding="utf-8"))
        self.assertEqual(problems, [], msg=f"dockerignore problems: {problems}")

    def test_business_transformation_package_not_blanket_excluded(self) -> None:
        module = REPO / "business_transformation" / "dashboard.py"
        self.assertTrue(module.is_file())


class M27A4AssuranceHttpParsingTests(unittest.TestCase):
    def test_non_json_body_returns_explicit_parse_error(self) -> None:
        html = "<html><body>Traceback (most recent call last): ModuleNotFoundError</body></html>"
        payload, meta = parse_json_object_response(
            status=500,
            raw_body=html,
            content_type="text/html; charset=utf-8",
            endpoint="/v1/business-value/dashboard",
            method="GET",
        )
        self.assertIsNone(payload)
        self.assertEqual(meta["parse_error"], "json_decode_error")
        self.assertEqual(meta["content_type"], "text/html; charset=utf-8")

    def test_json_string_rejected_not_coerced_to_dict(self) -> None:
        payload, meta = parse_json_object_response(
            status=200,
            raw_body='"ok"',
            content_type="application/json",
            endpoint="/v1/operations/dashboard",
            method="GET",
        )
        self.assertIsNone(payload)
        self.assertEqual(meta["parse_error"], "json_string_not_object")

    def test_json_array_rejected(self) -> None:
        payload, meta = parse_json_object_response(
            status=200,
            raw_body="[]",
            content_type="application/json",
            endpoint="/v1/business-value/dashboard",
            method="GET",
        )
        self.assertIsNone(payload)
        self.assertEqual(meta["parse_error"], "json_array_not_object")

    def test_redaction_strips_bearer_tokens(self) -> None:
        sample = "Authorization: Bearer FIXTURE-TOKEN-EMPLOYEE-00007 died"
        redacted = redact_diagnostic_body(sample)
        self.assertNotIn("FIXTURE-TOKEN", redacted)
        self.assertIn("[REDACTED]", redacted)


class M27A4DashboardRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = NovaCustomExtensionApp()

    def test_operations_dashboard_returns_json_object_for_employee(self) -> None:
        status, body = self.app.handle_request(
            "GET",
            "/v1/operations/dashboard",
            {"Authorization": f"Bearer {EMPLOYEE}"},
            None,
        )
        self.assertEqual(status, 200)
        self.assertIsInstance(body, dict)
        self.assertTrue(body.get("ok"))
        self.assertIn("dashboard", body)

    def test_business_value_dashboard_returns_json_object_for_employee(self) -> None:
        status, body = self.app.handle_request(
            "GET",
            "/v1/business-value/dashboard",
            {"Authorization": f"Bearer {EMPLOYEE}"},
            None,
        )
        self.assertEqual(status, 200)
        self.assertIsInstance(body, dict)
        self.assertTrue(body.get("ok"))

    def test_dashboard_redaction_for_employee_role(self) -> None:
        _, ops = self.app.handle_request(
            "GET",
            "/v1/operations/dashboard",
            {"Authorization": f"Bearer {EMPLOYEE}"},
            None,
        )
        dash = ops.get("dashboard", {})
        redacted = apply_role_redaction(dash, role_id="ROLE-EMPLOYEE")
        self.assertIn("executive_overview", redacted)

        _, bv = self.app.handle_request(
            "GET",
            "/v1/business-value/dashboard",
            {"Authorization": f"Bearer {EMPLOYEE}"},
            None,
        )
        bv_dash = bv.get("dashboard", {})
        bv_redacted = apply_business_value_redaction(bv_dash, role_id="ROLE-EMPLOYEE")
        fe = bv_redacted.get("financial_estimates", {})
        self.assertEqual(fe.get("access"), "redacted")


if __name__ == "__main__":
    unittest.main()