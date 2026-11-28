"""M22 operational observability and operating model tests."""

from __future__ import annotations

import json
import unittest
import uuid
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from enterprise_operations.alerts import AlertStateStore, evaluate_alerts
from enterprise_operations.dashboard import render_operations_html
from enterprise_operations.incidents import IncidentManager
from enterprise_operations.metrics import calculate_metrics
from enterprise_operations.readiness_gate import evaluate_operational_readiness
from enterprise_operations.sli_slo import compute_error_budget, compute_sli
from enterprise_operations.telemetry_contract import EnterpriseTelemetryEvent, validate_event_dict
from security_assurance.audit_contract import sanitise_mapping

REPO = Path(__file__).resolve().parents[1]


class M22TelemetryContractTests(unittest.TestCase):
    def test_contract_validation(self) -> None:
        ev = EnterpriseTelemetryEvent.create(
            event_type="probe",
            correlation_id="CORR-T",
            service_name="test",
            telemetry_kind="operational_log",
        )
        ok, errors = ev.validate()
        self.assertTrue(ok)
        self.assertEqual(errors, [])

    def test_sanitisation_redacts_secrets(self) -> None:
        d = sanitise_mapping({"api_key": "secret-value", "safe": "ok"})
        self.assertEqual(d["api_key"], "[REDACTED]")
        payload = EnterpriseTelemetryEvent.create(
            event_type="probe",
            correlation_id="CORR-T",
            service_name="test",
            telemetry_kind="security_audit",
            detail={"authorization": "Bearer x"},
        ).to_dict()
        ok, _ = validate_event_dict(payload)
        self.assertTrue(ok)


class M22SloTests(unittest.TestCase):
    def test_zero_denominator(self) -> None:
        sli = compute_sli(successful=0, total_eligible=0)
        self.assertIn("insufficient_observation_coverage", sli["errors"])

    def test_error_budget_insufficient(self) -> None:
        budget = compute_error_budget(slo_target=0.99, observation_window_operations=0, successful=0)
        self.assertEqual(budget["status"], "insufficient_observation_coverage")


class M22AlertTests(unittest.TestCase):
    def test_alert_deduplication(self) -> None:
        store = AlertStateStore()
        alert = {
            "alert_id": "ALR-TEST",
            "affected_service": "SVC-MCP",
            "severity": "P3",
            "detection_timestamp_utc": "2026-01-01T00:00:00+00:00",
        }
        first = store.evaluate(alert)
        second = store.evaluate(alert)
        self.assertFalse(first["deduplicated"])
        self.assertTrue(second["deduplicated"])


class M22IncidentTests(unittest.TestCase):
    def test_incident_requires_evidence_to_resolve(self) -> None:
        mgr = IncidentManager()
        created = mgr.create_from_alert(
            {
                "alert_id": "ALR-TEST",
                "severity": "P2",
                "operational_owner": "owner",
                "alert_instance_id": "ALR-1",
            },
            incident_class="service",
        )
        self.assertIsNone(mgr.resolve(created["incident_id"], evidence={}, require_evidence=True))
        resolved = mgr.resolve(
            created["incident_id"],
            evidence={"recovery_validated": True, "revalidation_completed": True},
        )
        self.assertIsNotNone(resolved)
        assert resolved is not None
        self.assertEqual(resolved["status"], "resolved")


class M22DashboardTests(unittest.TestCase):
    def test_unauthorised_dashboard_html(self) -> None:
        html_body = render_operations_html(role_id="ROLE-EMPLOYEE", payload={}, authorised=False)
        self.assertIn("Authorisation required", html_body)

    def test_dashboard_escaping(self) -> None:
        html_body = render_operations_html(
            role_id="ROLE-IT-OPERATIONS",
            payload={"generated_at_utc": "now", "executive_overview": {"x": "<script>"}},
            authorised=True,
        )
        self.assertNotIn("<script>", html_body.replace("&lt;script&gt;", ""))
        self.assertIn("&lt;script&gt;", html_body)


class M22GateIndependenceTests(unittest.TestCase):
    def test_m2_copilot_gate_preserved(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_readiness_gate_negative_missing_correlation(self) -> None:
        result = evaluate_operational_readiness(
            trace_evidence={"scenario_b": {}, "scenario_f": {}},
            metrics={"metric_count": 1},
            alerts={"rules_evaluated": 1},
            incidents={"incidents": []},
            recovery={"scenarios_executed": 6},
        )
        self.assertFalse(result["local_operational_readiness_passed"])
        self.assertIn("missing_scenario_b_correlation", result["failures"])


class M22CorrelationTransportTests(unittest.TestCase):
    def test_scenario_f_correlation_id_present(self) -> None:
        from enterprise_operations.correlation import correlate_scenario_f

        evidence = correlate_scenario_f()
        self.assertTrue(evidence.get("correlation_id"))
        self.assertGreater(len(evidence.get("spans", [])), 0)


if __name__ == "__main__":
    unittest.main()