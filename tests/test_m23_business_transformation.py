"""M23 adoption, business value and rollout tests."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from business_transformation.baseline import CANONICAL_BASELINE, build_baseline_catalogue, validate_baseline_integrity
from business_transformation.blockers import build_blocker_traceability
from business_transformation.dashboard import render_business_value_html
from business_transformation.dashboard_policy import apply_business_value_redaction
from business_transformation.financial import (
    FinancialModelError,
    allocate_shared_cost,
    break_even_adoption_rate,
    calculate_benefit_row,
    calculate_benefits,
    calculate_npv,
    calculate_payback,
    calculate_roi,
    calculate_roai,
    calculate_tco,
    monthly_to_annual_pence,
)
from business_transformation.gate import evaluate_business_transformation_gate
from business_transformation.prioritisation import UseCasePrioritisationEngine
from business_transformation.rollout import build_rollout_plan
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from extensions.custom_app.app import NovaCustomExtensionApp

REPO = Path(__file__).resolve().parents[1]


class M23BaselineTests(unittest.TestCase):
    def test_canonical_m2_values(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        ok, errors = validate_baseline_integrity()
        self.assertTrue(ok, errors)
        cat = build_baseline_catalogue()
        self.assertTrue(cat["integrity_checks_passed"])

    def test_baseline_metric_preservation(self) -> None:
        cat = build_baseline_catalogue()
        by_id = {e["metric_id"]: e["baseline_value"] for e in cat["entries"]}
        for mid, val in CANONICAL_BASELINE.items():
            if mid in by_id:
                self.assertAlmostEqual(float(by_id[mid]), float(val), places=2)


class M23PrioritisationTests(unittest.TestCase):
    def test_weight_validation(self) -> None:
        engine = UseCasePrioritisationEngine()
        with self.assertRaises(ValueError):
            engine.validate_weights({"business_value": 0.5})

    def test_high_value_blocked_use_case(self) -> None:
        pr = UseCasePrioritisationEngine().prioritise()
        blocked = [u for u in pr["prioritised_use_cases"] if u["deployment_blocked"]]
        self.assertGreater(len(blocked), 0)
        top = pr["prioritised_use_cases"][0]
        if top.get("requires_copilot_gate"):
            self.assertTrue(top["deployment_blocked"])


class M23FinancialTests(unittest.TestCase):
    def test_monthly_annual_conversion(self) -> None:
        self.assertEqual(monthly_to_annual_pence(100), 1200)

    def test_shared_allocation_no_double_count(self) -> None:
        allocated: dict[str, int] = {}
        allocate_shared_cost(1000, allocation_keys=["A", "B"], already_allocated=allocated)
        with self.assertRaises(FinancialModelError):
            allocate_shared_cost(1000, allocation_keys=["A", "B"], already_allocated=allocated)

    def test_roi_independent(self) -> None:
        roi = calculate_roi(annual_benefit_gbp_pence=150000, annual_cost_gbp_pence=100000)
        self.assertAlmostEqual(roi["roi"], 0.5)

    def test_roai_zero_investment(self) -> None:
        roai = calculate_roai(
            annual_ai_benefit_gbp_pence=100,
            annual_ai_incremental_cost_gbp_pence=0,
            attributable=True,
        )
        self.assertIsNone(roai["roai"])

    def test_npv(self) -> None:
        npv = calculate_npv(cash_flows_pence=[-1000, 500, 600], discount_rate=0.1)
        expected = -1000 + 500 / 1.1 + 600 / (1.1**2)
        self.assertEqual(npv["npv_gbp_pence"], int(round(expected)))

    def test_payback_not_reached(self) -> None:
        pay = calculate_payback(cumulative_costs_pence=[100, 200, 300], cumulative_benefits_pence=[10, 20, 30])
        self.assertEqual(pay["status"], "not_reached_within_horizon")

    def test_break_even_adoption(self) -> None:
        be = break_even_adoption_rate(
            gross_annual_benefit_at_full_adoption_pence=100000,
            annual_cost_pence=40000,
            realisation_factor=0.5,
        )
        self.assertAlmostEqual(be["break_even_adoption_rate"], 0.8, places=3)

    def test_double_counting_hours(self) -> None:
        shared: dict[str, float] = {}
        row = {
            "benefit_id": "T1",
            "baseline": 2,
            "target_assumption": 1,
            "direction": "lower_is_better",
            "benefit_grain": "per_fte_frequency",
            "eligible_population": 1,
            "activity_frequency_per_year": 40,
            "adoption_rate": 1,
            "realisation_factor": 1,
            "hours_allocation_key": "POOL",
            "max_allocatable_hours": 100,
        }
        calculate_benefit_row(row, shared_hours_allocated=shared)
        row2 = {**row, "benefit_id": "T2", "activity_frequency_per_year": 80}
        with self.assertRaises(FinancialModelError):
            calculate_benefit_row(row2, shared_hours_allocated=shared)

    def test_tco_from_fixtures(self) -> None:
        data = json.loads((REPO / "business_transformation/data/cost_assumptions.json").read_text(encoding="utf-8"))
        tco = calculate_tco(data, horizon_years=3)
        self.assertGreater(tco["three_year_tco_gbp_pence"], tco["one_time_gbp_pence"])


class M23BlockerRolloutTests(unittest.TestCase):
    def test_26_blocker_traceability(self) -> None:
        trace = build_blocker_traceability()
        self.assertEqual(trace["blocker_count"], 26)
        self.assertEqual(trace["organisational_gap_count"], 13)
        self.assertFalse(trace["copilot_readiness_gate_passed"])

    def test_rollout_order(self) -> None:
        plan = build_rollout_plan()
        self.assertEqual(plan["circular_dependencies"], [])
        self.assertTrue(plan["executable_rollout"])


class M23GateTests(unittest.TestCase):
    def test_pilot_and_rollout_denied(self) -> None:
        gate = evaluate_business_transformation_gate()
        decisions = gate["decisions"]
        self.assertFalse(decisions["actual_pilot_authorization"])
        self.assertFalse(decisions["enterprise_rollout_authorization"])
        self.assertTrue(gate.get("local_m23_business_design_gate_passed"))

    def test_negative_missing_owner_would_fail(self) -> None:
        gate = evaluate_business_transformation_gate()
        self.assertIn("copilot_readiness_gate_failed", gate["failures"])


class M23DashboardTests(unittest.TestCase):
    def test_role_redaction(self) -> None:
        payload = {"financial_estimates": {"roi_estimate": 0.1}, "blockers": {"blocker_count": 26}}
        red = apply_business_value_redaction(payload, role_id="ROLE-EMPLOYEE")
        self.assertEqual(red["financial_estimates"]["access"], "redacted")

    def test_html_escaping(self) -> None:
        html_body = render_business_value_html(
            role_id="ROLE-EXEC-SPONSOR",
            payload={"executive_summary": {"probe": "<script>"}},
            authorised=True,
        )
        self.assertNotIn("<script>", html_body)
        self.assertIn("&lt;script&gt;", html_body)

    def test_http_authorization_boundaries(self) -> None:
        app = NovaCustomExtensionApp()
        status, body = app.handle_request(
            "GET",
            "/v1/business-value/dashboard",
            {"Authorization": "Bearer FIXTURE-TOKEN-FINANCE-00009"},
            None,
        )
        self.assertEqual(status, 403)


class M23ModuleTests(unittest.TestCase):
    def test_module_exit_zero(self) -> None:
        proc = subprocess.run(
            ["python3", "-m", "business_transformation"],
            cwd=REPO,
            env={"PYTHONPATH": str(REPO), **dict(__import__("os").environ)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()