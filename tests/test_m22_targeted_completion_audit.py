"""M22 targeted completion audit — telemetry, incidents, dashboard, gates."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from agent_evaluation.reliability_harness import probe_ambiguous_mutation_committed_reconciliation
from enterprise_operations.alerts import AlertStateStore, evaluate_alerts
from enterprise_operations.correlation import build_distributed_trace_evidence, summarize_trace_transport
from enterprise_operations.incidents import IncidentManager
from enterprise_operations.metrics import calculate_metrics
from enterprise_operations.readiness_gate import evaluate_operational_readiness
from enterprise_operations.recovery import probe_controlled_evaluation_gate_failure, run_recovery_scenarios
from enterprise_operations.sli_slo import build_slo_report, compute_sli
from extensions.custom_app.app import NovaCustomExtensionApp

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"


class M22TelemetryAudit(unittest.TestCase):
    def test_transport_spans_exclude_scenario_boundary_only(self) -> None:
        trace = build_distributed_trace_evidence()
        summary = trace["transport_summary"]
        self.assertGreaterEqual(summary["distributed_transport_span_total"], 1)
        self.assertFalse(summary.get("in_process_audit_counted_as_distributed_transport"))
        self.assertEqual(summary["session_transport_observations"], summary["distributed_transport_span_total"])
        origins = summary["span_origins"]
        self.assertGreater(origins.get("mcp_stdio_subprocess", 0), 0)

    def test_conceptual_spans_not_counted_as_transport(self) -> None:
        trace = build_distributed_trace_evidence()
        for scen in (trace["scenario_b"], trace["scenario_f"]):
            for span in scen.get("spans", []):
                if span.get("span_origin") == "scenario_boundary":
                    self.assertFalse(span.get("transport_actual"))
                if span.get("span_origin") == "orchestration_in_process":
                    self.assertFalse(span.get("transport_actual"))

    def test_metrics_explain_subprocess_audit_isolation(self) -> None:
        trace = build_distributed_trace_evidence()
        metrics = calculate_metrics(observation_window="audit", trace_bundle=trace)
        note = metrics["telemetry_collection_note"]
        self.assertIn("subprocess", note["subprocess_isolation_explanation"].lower())
        self.assertFalse(note["operational_availability_claimed"])


class M22SloIntegrity(unittest.TestCase):
    def test_single_success_does_not_claim_availability_sli(self) -> None:
        report = build_slo_report(local_success=1, local_total=1, latency_samples=[10.0])
        for svc in report["services"]:
            self.assertFalse(svc["local_session_sli_eligible"])
            self.assertIn("insufficient_observation_coverage", svc["sli_calculation"]["errors"])

    def test_observed_zero_vs_missing(self) -> None:
        sli_zero = compute_sli(successful=0, total_eligible=5)
        self.assertEqual(sli_zero["success_rate_sli"], 0.0)
        sli_missing = compute_sli(successful=0, total_eligible=0)
        self.assertIsNone(sli_missing["success_rate_sli"])


class M22IncidentLifecycle(unittest.TestCase):
    def test_incident_not_resolved_without_recovery(self) -> None:
        mgr = IncidentManager()
        inc = mgr.create_from_alert(
            {
                "alert_id": "ALR-RETRY-EXHAUSTION",
                "severity": "P2",
                "operational_owner": "Integration engineering",
                "alert_instance_id": "ALR-X",
            },
            incident_class="integration",
        )
        self.assertIsNone(
            mgr.resolve(inc["incident_id"], evidence={"recovery_probe": {"recovered": False}}, require_evidence=True)
        )
        unresolved = mgr.list_incidents()[0]
        self.assertEqual(unresolved["status"], "open")

    def test_alert_deduplication_does_not_close_incident(self) -> None:
        store = AlertStateStore()
        alert = {
            "alert_id": "ALR-TEST",
            "affected_service": "SVC-MCP",
            "severity": "P3",
            "detection_timestamp_utc": "2026-01-01T00:00:00+00:00",
        }
        mgr = IncidentManager()
        first_alert = store.evaluate(alert)
        mgr.create_from_alert(first_alert, incident_class="service")
        store.evaluate(alert)
        self.assertEqual(mgr.list_incidents()[0]["status"], "open")


class M22RecoveryAudit(unittest.TestCase):
    def test_mcp_retry_exhaustion_attempt_limit(self) -> None:
        recovery = run_recovery_scenarios()
        inc1 = recovery["incidents"]["INC-1-mcp-retry-exhaustion"]
        self.assertTrue(inc1["read_retry_exhausted"])
        self.assertEqual(inc1["configured_max_attempts"], 3)
        self.assertFalse(inc1["recovered"])

    def test_ambiguous_mutation_persisted_counts(self) -> None:
        probe = probe_ambiguous_mutation_committed_reconciliation()
        auth = probe.get("authoritative_persistence_counts") or {}
        self.assertTrue(probe.get("duplicate_reconciliation_suppressed"))
        self.assertTrue(probe.get("transaction_evidence_complete"), auth)
        self.assertEqual(auth.get("business_records"), 1)
        self.assertEqual(auth.get("integration_events"), 1)
        self.assertEqual(auth.get("approval_consumptions"), 1)
        self.assertEqual(auth.get("idempotency_records"), 1)

    def test_salesforce_dead_letter_not_marked_recovered(self) -> None:
        recovery = run_recovery_scenarios()
        inc4 = recovery["incidents"]["INC-4-salesforce-sync-failure"]
        self.assertTrue(inc4["detected"])
        self.assertFalse(inc4["recovered"])

    def test_gate_failure_negative_path_isolated(self) -> None:
        from enterprise_operations.recovery import probe_controlled_evaluation_gate_failure

        neg = probe_controlled_evaluation_gate_failure()
        self.assertTrue(neg["controlled_gate_execution"])
        self.assertTrue(neg["canonical_gate_files_unmodified"])
        self.assertTrue(neg["m20_failure_alert_detected"])
        self.assertTrue(neg["unauthorized_resolution_denied"])
        gate = json.loads((REPO / "agent_evaluation/output/evaluation_readiness_gate.json").read_text(encoding="utf-8"))
        self.assertTrue(gate["evaluation_gate_passed"])


class M22DashboardHttpAudit(unittest.TestCase):
    def test_unauthenticated_dashboard_denied(self) -> None:
        app = NovaCustomExtensionApp()
        status, payload = app.handle_request("GET", "/v1/operations/dashboard", {}, None)
        self.assertEqual(status, 401)

    def test_employee_limited_dashboard_ok(self) -> None:
        app = NovaCustomExtensionApp()
        status, payload = app.handle_request(
            "GET",
            "/v1/operations/dashboard",
            {"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"},
            None,
        )
        self.assertEqual(status, 200)
        dash = payload["dashboard"]
        self.assertNotIn("security_governance", dash)
        self.assertIn("restricted_views", dash)
        self.assertEqual(dash["restricted_views"]["security_incidents"], "not_exposed")

    def test_employee_denied_security_analytical_query(self) -> None:
        app = NovaCustomExtensionApp()
        body = json.dumps({"question_key": "security_incident_trend"}).encode()
        status, payload = app.handle_request(
            "POST",
            "/v1/analytical/ask",
            {"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"},
            body,
        )
        self.assertEqual(status, 403)
        self.assertIn("ANALYTICAL_ACCESS_DENIED", payload.get("reason_codes", []))

    def test_finance_role_denied_operations_dashboard(self) -> None:
        app = NovaCustomExtensionApp()
        status, _ = app.handle_request(
            "GET",
            "/v1/operations/dashboard",
            {"Authorization": "Bearer FIXTURE-TOKEN-FINANCE-00009"},
            None,
        )
        self.assertEqual(status, 403)

    def test_no_token_in_html_portal(self) -> None:
        app = NovaCustomExtensionApp()
        _, _, html_body = app.handle_ui_get("")
        self.assertNotIn("FIXTURE-TOKEN", html_body)


class M22ReadinessGateAudit(unittest.TestCase):
    def test_gate_fails_missing_transport(self) -> None:
        result = evaluate_operational_readiness(
            trace_evidence={"scenario_b": {}, "scenario_f": {}, "transport_summary": {"minimum_transport_boundary_met": False}},
            metrics={"metric_count": 9},
            alerts={"rules_evaluated": 1},
            incidents={"incidents": []},
            recovery={"scenarios_executed": 6, "controlled_gate_failure_negative_path": {"m20_failure_alert_detected": True}},
        )
        self.assertFalse(result["local_operational_readiness_passed"])

    def test_cli_exit_code_on_gate_failure(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "from enterprise_operations.readiness_gate import evaluate_operational_readiness; "
                "import sys; r=evaluate_operational_readiness("
                "trace_evidence={}, metrics={}, alerts={}, incidents={}, recovery={}); "
                "sys.exit(0 if r['local_operational_readiness_passed'] else 1)",
            ],
            cwd=REPO,
            env={"PYTHONPATH": str(REPO)},
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 1)


class M22ProgrammeIntegrity(unittest.TestCase):
    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c")

    def test_module_exit_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "enterprise_operations"],
            cwd=REPO,
            env={"PYTHONPATH": str(REPO)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()